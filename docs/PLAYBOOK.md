# Playbook de Seguridad — MercadoLab

Aplicación web de comercio (Flask + PostgreSQL) con **dos vulnerabilidades
controladas e intencionales**, implementadas como ejercicio académico sobre
nuestra propia aplicación de laboratorio. Este documento reúne los requisitos,
la infraestructura, la explicación de cada vulnerabilidad y los pasos para
explotarlas con evidencia.

- **VULN-XSS-01:** XSS almacenado en la factura de compra, usado para robar
  credenciales mediante un formulario falso.
- **VULN-PG-01:** PostgreSQL expuesto en la red con un rol de contraseña débil.

---

## 1. Requisitos (software, herramientas y plugins)

**Infraestructura y ejecución**

- Docker 29.x y Docker Compose (plugin `compose`) — para levantar la aplicación.
- Git — control de versiones del proyecto.
- Sistema operativo del servidor: Linux o Windows con Docker Desktop.

**Aplicación (fijado en `requirements.txt`, imagen base `python:3.11.18-slim`)**

- Flask 3.1.2 — framework web.
- psycopg[binary] 3.2.10 — driver de PostgreSQL (SQL directo, sin ORM).
- gunicorn 23.0.0 — servidor WSGI de producción.
- Pillow 11.3.0 — manejo de imágenes de producto.
- reportlab 4.4.4 — generación de la factura en PDF.
- pytest 8.4.2 — suite de pruebas (46 pruebas).
- PostgreSQL (imagen `postgres:latest`) como base de datos.

**Herramientas usadas para explotar y documentar**

- Cliente de PostgreSQL `psql` (paquete `postgresql-client`) — para VULN-PG-01.
- `nc` (netcat) — para comprobar que el puerto 5432 responde por la red.
- Playwright (Python) con Chromium — para automatizar el ataque XSS en el
  navegador y capturar las pantallas de evidencia.
- `hydra` (opcional) — para demostrar la fuerza bruta de la contraseña débil del
  rol de PostgreSQL.

---

## 2. Infraestructura

La aplicación corre con Docker Compose en dos contenedores sobre una red interna
de Docker:

```
                 Host / red del laboratorio
                 ┌───────────────────────────────────────────┐
                 │                                            │
   navegador ───▶│  :8000  ┌──────────────┐                  │
   del usuario   │         │  web          │  red interna     │
                 │         │  Flask+gunicorn│──────┐          │
                 │         └──────────────┘        │          │
                 │                                 ▼          │
   otra máquina  │  :5432  ┌──────────────┐   (puerto db)     │
   del lab   ───▶│ ◀──────▶│  db           │                  │
   (psql)        │  EXPUESTO│  PostgreSQL   │                  │
                 │         └──────────────┘                   │
                 └───────────────────────────────────────────┘
```

- **Servicio `web`:** Flask servido por gunicorn en el puerto `8000`, publicado
  al host. Patrón *app factory* (`create_app()`), blueprints por rol
  (auth, catalog, buyer, seller, admin). Lee la configuración de conexión y el
  `SECRET_KEY` desde variables de entorno (`.env`).
- **Servicio `db`:** PostgreSQL. Inicializa el esquema y los datos desde
  `./database` (montado en `/docker-entrypoint-initdb.d`). **Publica el puerto
  `5432` al host** (esto es parte de VULN-PG-01).
- **Datos sensibles:** usuarios (correo, rol, hash de contraseña) y facturas
  (nombre y correo del comprador).

**Puesta en marcha reproducible desde cero**

```
git clone https://github.com/pamelalexndra/segu.git
cd segu
cp .env.example .env            # definir SECRET_KEY y POSTGRES_PASSWORD; dejar POSTGRES_DB=mydb
docker compose up -d --build
```

La aplicación queda en `http://localhost:8000`. El rol vulnerable de PostgreSQL
(`admin` / `1234`) se crea solo al inicializar la base, desde `database/schema.sql`.

---

## 3. VULN-XSS-01 — XSS almacenado en la factura (robo de credenciales)

### Qué es

Cross-Site Scripting **almacenado**: el nombre de un producto se guarda con
HTML/JavaScript activo y se ejecuta en el navegador de la víctima cuando esta
abre la factura de su compra. El script muestra un formulario falso de "sesión
expirada" que envía el correo y la contraseña de la víctima a un endpoint
controlado por el atacante.

### Dónde está (en el código)

- `mercadolab/templates/invoice.html` — el nombre del artículo se renderiza con
  el filtro `|safe`, que desactiva el escape automático de Jinja:
  `<td>{{ item.name|safe }}</td>`.
- `mercadolab/__init__.py` — la cabecera `Content-Security-Policy` permite
  `script-src 'self' 'unsafe-inline'`, lo que habilita el `onerror` en línea.
- `mercadolab/__init__.py` — rutas de laboratorio `/__lab/captura` (recibe las
  credenciales) y `/__lab/capturas` (las muestra al atacante).
- `mercadolab/static/xss-captura.js` — script que dibuja el formulario falso y
  envía lo capturado.

### Por qué ocurre

El nombre del producto (`products.name`) solo se valida por longitud (hasta 140
caracteres), se copia tal cual a `order_items.name` al confirmar la compra
(`mercadolab/buyer.py`) y se imprime sin escapar en la factura. El resto de la
aplicación (catálogo, panel, perfil) sí escapa el contenido; la factura es la
única página vulnerable.

### Payload

Se usa como **nombre del producto**. En vez de un `alert`, carga el script del
formulario falso:

```
<img src=x onerror="s=document.createElement('script');s.src='/static/xss-captura.js';document.body.append(s)">
```

### Cómo obtiene el atacante el acceso de vendedor (cadena con VULN-PG-01)

Solo un vendedor o un admin puede poner el nombre de un producto, así que el
ataque necesita una cuenta de vendedor. En esta app hay dos caminos, ambos
triviales a propósito:

- **Credencial débil documentada:** la cuenta de vendedor demo es
  `seller@demo.invalid` con la contraseña `vendedor123`.
- **Encadenando VULN-PG-01:** con el PostgreSQL expuesto (`admin` / `1234`) se
  lee la tabla `users` y se obtiene el `password_hash` del vendedor; al ser una
  contraseña débil, se rompe con un diccionario (`hashcat`/`john` con `rockyou`).

Así las dos vulnerabilidades se conectan: la exposición de PostgreSQL entrega el
acceso que la inyección XSS necesita.

### Pasos de explotación (con evidencia)

**1. El vendedor (atacante) crea un producto cuyo nombre es el payload.**

Inicia sesión como vendedor (`seller@demo.invalid` / `vendedor123`) y abre
*Nuevo producto*.

![Login del vendedor](capturas/01-login-vendedor.png)

![Creación del producto con el payload](capturas/02-crear-producto-payload.png)

**2. La víctima (comprador) compra ese producto.**

Inicia sesión como comprador, agrega el producto al carrito y finaliza la compra.

![Carrito del comprador](capturas/03-carrito.png)

**3. Al abrir la factura, el XSS se ejecuta y aparece el formulario falso.**

El `onerror` del nombre carga `xss-captura.js`, que superpone un formulario
"Tu sesión expiró" sobre la factura real.

![Factura con el formulario falso superpuesto](capturas/04-factura-formulario-falso.png)

**4. La víctima "vuelve a iniciar sesión" y entrega sus credenciales.**

![Formulario falso con credenciales escritas](capturas/05-formulario-lleno.png)

**5. El atacante recupera las credenciales capturadas** en `/__lab/capturas`.

![Credenciales capturadas por el atacante](capturas/06-credenciales-capturadas.png)

### Impacto

El atacante obtiene el correo y la contraseña de cualquier comprador que abra su
factura, sin que la víctima note nada (el formulario desaparece tras enviarse).
Con esas credenciales puede suplantar a la víctima en la aplicación.

> Nota: la cookie de sesión tiene la marca `HttpOnly`, por lo que el JavaScript
> no puede leerla. Por eso el vector realista es el **robo de la contraseña**
> mediante el formulario falso, no el robo directo de la cookie.

### Mitigación

- Quitar `|safe` de `invoice.html` y mantener el escape automático de Jinja.
- Restaurar la CSP sin `'unsafe-inline'`.
- Eliminar las rutas `/__lab/*` y el archivo `xss-captura.js`.
- Validar el nombre del producto con una lista de caracteres permitidos.

---

## 4. VULN-PG-01 — PostgreSQL expuesto con rol de contraseña débil

### Qué es

El servicio de base de datos publica el puerto 5432 a toda la red del host, y el
esquema crea un rol (`admin`) con una contraseña trivial (`1234`) y permisos de
lectura sobre todas las tablas. Cualquier máquina de la red puede conectarse y
leer los datos sin pasar por la aplicación.

### Dónde está (en el código)

- `docker-compose.yml` — el servicio `db` publica el puerto:
  `ports: - "5432:5432"`.
- `database/schema.sql` — crea el rol vulnerable:
  `CREATE ROLE admin LOGIN PASSWORD '1234';` con `GRANT SELECT` sobre todas las
  tablas.

### Por qué ocurre

En una instalación correcta, PostgreSQL solo debería ser accesible desde el
servicio `web` por la red interna de Docker, y nunca debería existir un rol con
una contraseña tan débil. Aquí ambas cosas se dejaron a propósito.

### Pasos de explotación (con evidencia)

Desde **otra máquina de la red del laboratorio** (en la demo, la IP del servidor
es `192.168.0.7`):

1. Comprobar que el puerto responde por la red: `nc -zv 192.168.0.7 5432`.
2. Conectarse con el rol débil y **extraer los datos** de usuarios y facturas.
3. La contraseña `1234` se obtiene en segundos con fuerza bruta
   (`hydra -l admin -P rockyou.txt postgres://192.168.0.7`).
4. El rol es de solo lectura, pero la fuga de datos ya es un impacto real.

Salida real de la explotación (ver `docs/capturas/pg-explotacion.txt`):

```
$ nc -zv 192.168.0.7 5432
Connection to 192.168.0.7 5432 port [tcp/postgresql] succeeded!

$ PGPASSWORD=1234 psql -h 192.168.0.7 -U admin -d mydb -c "SELECT id,name,email,role FROM users;"
 id |       name        |        email        |  role
----+-------------------+---------------------+--------
  1 | Ana Coleccionista | buyer@demo.invalid  | buyer
  2 | Estudio Norte     | seller@demo.invalid | seller
  3 | Administración    | admin@demo.invalid  | admin
(3 rows)

$ PGPASSWORD=1234 psql -h 192.168.0.7 -U admin -d mydb -c "DELETE FROM users;"
ERROR:  permission denied for table users
```

### Impacto

Fuga de datos personales (nombres, correos y roles de todos los usuarios, y los
datos de los compradores en las facturas) desde fuera de la aplicación, sin
autenticarse en ella. Es una exposición directa de la base de datos.

### Mitigación

- Quitar el bloque `ports` del servicio `db` (o limitarlo a `127.0.0.1:5432:5432`).
- Bloquear el puerto 5432 en el firewall del host.
- Eliminar el rol `admin` débil; usar contraseñas fuertes guardadas en `.env`.

---

## 5. Resumen de mitigaciones

Para entregar una versión **sin** vulnerabilidades bastaría con: restaurar el
escape en la factura y la CSP estricta, eliminar las rutas y el script de
laboratorio, dejar de publicar el puerto 5432 y eliminar el rol `admin` débil.
En este proyecto las vulnerabilidades se mantienen a propósito, documentadas con
el identificador `VULN-XSS-01` y `VULN-PG-01` en el código.

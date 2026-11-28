# Playbook de Seguridad — MercadoLab

Guía paso a paso para **descubrir** y **explotar** las dos vulnerabilidades
controladas de MercadoLab (Flask + PostgreSQL), implementadas a propósito como
ejercicio académico sobre nuestra propia aplicación de laboratorio.

Cada vulnerabilidad se presenta en tres fases, como lo haría un atacante real:

1. **Descubrimiento** — cómo se encuentra la vulnerabilidad sin conocer el código.
2. **Acceso / explotación** — cómo se aprovecha.
3. **Impacto** — qué daño concreto produce.

- **VULN-XSS-01:** XSS almacenado en la factura, usado para robar credenciales.
- **VULN-PG-01:** PostgreSQL expuesto en la red con un rol de contraseña débil.

Además, las dos vulnerabilidades **se encadenan**: la base de datos expuesta
entrega el acceso de vendedor que el XSS necesita (ver la sección final).

---

## 1. Requisitos (software, herramientas y plugins)

**Infraestructura y ejecución**

- Docker 29.x y Docker Compose — para levantar la aplicación.
- Git — control de versiones.
- VirtualBox — la entrega se instala como máquina virtual.

**Aplicación (fijado en `requirements.txt`, imagen base `python:3.11.18-slim`)**

- Flask 3.1.2, psycopg[binary] 3.2.10, gunicorn 23.0.0, Pillow 11.3.0,
  reportlab 4.4.4, pytest 8.4.2, y PostgreSQL (imagen `postgres:latest`).

**Herramientas usadas para descubrir y explotar**

- `nmap` — descubrir puertos y servicios abiertos en el objetivo.
- Cliente `psql` (`postgresql-client`) — conectarse a PostgreSQL.
- `hydra` — fuerza bruta de contraseñas; `hashcat` / `john` — crackear hashes.
- Un navegador (o Playwright + Chromium) — para el XSS y capturar evidencia.

---

## 2. Infraestructura

La aplicación corre con Docker Compose en dos contenedores sobre una red interna:

```
                 Host / red del laboratorio
   navegador ───▶ :8000  web  (Flask + gunicorn) ──┐  red interna de Docker
   otra maq. ───▶ :5432  db   (PostgreSQL)  ◀───────┘   (db:5432)
                         EXPUESTO al host (VULN-PG-01)
```

- **Servicio `web`:** Flask servido por gunicorn en el puerto `8000` (publicado).
  Patrón *app factory*, blueprints por rol (auth, catalog, buyer, seller, admin).
- **Servicio `db`:** PostgreSQL. Inicializa esquema y datos desde `./database`.
  **Publica el puerto `5432` al host** (esto es parte de VULN-PG-01).
- **Datos sensibles:** usuarios (correo, rol, hash de contraseña) y facturas.

**Puesta en marcha desde cero**

```
git clone https://github.com/pamelalexndra/segu.git
cd segu
cp .env.example .env            # definir SECRET_KEY y POSTGRES_PASSWORD; dejar POSTGRES_DB=mydb
docker compose up -d --build
```

La aplicación queda en `http://localhost:8000`.

**Cuentas de prueba** (en la base sembrada):

- Vendedor: `seller@demo.invalid` / `vendedor123` (contraseña débil, a propósito).
- Comprador: `buyer@demo.invalid`.
- Admin: `admin@demo.invalid`.

---

## 3. VULN-XSS-01 — XSS almacenado en la factura (robo de credenciales)

### Qué es

**Cross-Site Scripting almacenado:** un atacante guarda código (HTML/JavaScript)
en la base de datos, y ese código **se ejecuta en el navegador de otra persona**
cuando esta abre la página donde aparece. Es "almacenado" (no "reflejado")
porque el código queda guardado y golpea a todo el que vea esa página.

### Fase 1 — Descubrimiento: ¿cómo se encuentra?

Un atacante no ve el código fuente; prueba **dónde se refleja lo que escribe**.
El método es inyectar un valor de prueba en cada campo y observar si la
aplicación lo muestra como **texto** (seguro) o lo **interpreta como HTML**
(vulnerable).

1. Como vendedor, crear un producto cuyo **nombre** sea una sonda de prueba, por
   ejemplo un trozo de HTML visible:

   ```
   <img src=x onerror="document.body.insertAdjacentHTML('afterbegin','<h1 style=color:red>XSS EJECUTADO</h1>')">
   ```

2. **Revisar el catálogo / la ficha del producto.** Ahí el nombre aparece como
   **texto literal**, con los `<` y `>` visibles. Eso indica que esa página
   **sí escapa** la entrada y no es vulnerable.

   ![En la ficha del producto el payload se muestra como texto: la página escapa la entrada](capturas/descubrimiento-01-catalogo-escapa.png)

3. **Comprar el producto y abrir la factura.** Aquí el mismo nombre **se ejecuta**:
   aparece el banner rojo "XSS EJECUTADO". Eso confirma que **la factura no escapa
   la entrada** y es la página vulnerable: hemos encontrado el XSS.

   ![En la factura el mismo payload se ejecuta: aparece el banner inyectado](capturas/descubrimiento-02-factura-ejecuta.png)

**Por qué ocurre (confirmado en el código):** la factura imprime el nombre con el
filtro `|safe` de Jinja (`mercadolab/templates/invoice.html`), que desactiva el
escape automático. El nombre llega desde `products.name` (validado solo por
longitud), se copia a `order_items.name` al comprar (`mercadolab/buyer.py`) y se
renderiza sin escapar. Además, la cabecera `Content-Security-Policy` se relajó a
`script-src 'self' 'unsafe-inline'` (`mercadolab/__init__.py`), lo que permite
ejecutar scripts en línea como el `onerror`.

### Fase 2 — Acceso: conseguir una cuenta de vendedor

Solo un vendedor o un admin puede poner el nombre de un producto, así que el
ataque necesita una cuenta de vendedor. Hay dos caminos, ambos triviales a
propósito:

- **Credencial débil documentada:** `seller@demo.invalid` / `vendedor123`.
- **Encadenando VULN-PG-01:** con el PostgreSQL expuesto se lee el `password_hash`
  del vendedor desde la tabla `users` y, al ser una contraseña débil, se rompe con
  un diccionario (`hashcat`/`john` con `rockyou`).

### Fase 3 — Explotación: del banner al robo de credenciales

Una vez confirmado que la factura ejecuta código, se cambia la sonda inofensiva
por un **payload armado** que roba credenciales. El nombre del producto pasa a
cargar el script del laboratorio:

```
<img src=x onerror="s=document.createElement('script');s.src='/static/xss-captura.js';document.body.append(s)">
```

Ese script (`mercadolab/static/xss-captura.js`) dibuja un **formulario falso de
"sesión expirada"** y envía lo que la víctima escriba a `/__lab/captura`.

**Paso a paso del ataque, con evidencia:**

**1. El vendedor (atacante) crea el producto con el payload armado.**

Inicia sesión como vendedor (`seller@demo.invalid` / `vendedor123`) y abre
*Nuevo producto*.

![Login del vendedor](capturas/01-login-vendedor.png)

![Creación del producto con el payload](capturas/02-crear-producto-payload.png)

**2. La víctima (comprador) compra ese producto.**

![Carrito del comprador](capturas/03-carrito.png)

**3. Al abrir la factura, el payload carga el script y aparece el formulario falso.**

![Factura con el formulario falso superpuesto](capturas/04-factura-formulario-falso.png)

**4. La víctima "vuelve a iniciar sesión" y entrega sus credenciales.**

![Formulario falso con credenciales escritas](capturas/05-formulario-lleno.png)

**5. El atacante recupera las credenciales capturadas** en `/__lab/capturas`.

![Credenciales capturadas por el atacante](capturas/06-credenciales-capturadas.png)

### Impacto

El atacante obtiene el correo y la contraseña de cualquier comprador que abra su
factura, sin que la víctima note nada (el formulario desaparece al enviarse). Con
esas credenciales suplanta a la víctima en la aplicación.

> La cookie de sesión tiene la marca `HttpOnly`, así que el JavaScript no puede
> leerla. Por eso el vector realista es el **robo de la contraseña** mediante el
> formulario falso, y no el robo directo de la cookie.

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
solo lectura sobre todas las tablas. Cualquier máquina de la red puede conectarse
y leer los datos **sin pasar por la aplicación**.

### Fase 1 — Descubrimiento: escanear el objetivo

El atacante escanea los puertos del objetivo con `nmap`. El hallazgo clave es que
el puerto **5432/PostgreSQL está abierto**, algo que en una instalación correcta
no debería verse desde la red.

```
$ nmap -sV -p 1-10000 192.168.0.7

PORT     STATE SERVICE    VERSION
5432/tcp open  postgresql PostgreSQL DB 9.6.0 or later
8000/tcp open  http-alt   gunicorn
```

### Fase 2 — Acceso: credencial débil

Con el puerto abierto, el atacante prueba credenciales débiles o por defecto. La
cuenta `admin` con la contraseña `1234` entra de inmediato; esa misma contraseña
se podría obtener crackeando el hash filtrado de la tabla `users`, o con fuerza
bruta (`hydra -l admin -P rockyou.txt postgres://192.168.0.7`).

```
$ PGPASSWORD=1234 psql -h 192.168.0.7 -U admin -d mydb -c "\du"
    Role name     |   Attributes
------------------+----------------
 admin            |
 mercadolab_app   |
 mercadolab_owner |
 postgres         | Superuser, ...
```

### Fase 3 — Impacto: fuga de datos

Ya dentro, el atacante extrae datos sensibles directamente de la base, sin tocar
la aplicación web:

```
$ PGPASSWORD=1234 psql -h 192.168.0.7 -U admin -d mydb -c "SELECT id,name,email,role FROM users;"
 id |       name        |        email        |  role
----+-------------------+---------------------+--------
  1 | Ana Coleccionista | buyer@demo.invalid  | buyer
  2 | Estudio Norte     | seller@demo.invalid | seller
  3 | Administración    | admin@demo.invalid  | admin

$ PGPASSWORD=1234 psql -h 192.168.0.7 -U admin -d mydb -c "DELETE FROM users;"
ERROR:  permission denied for table users
```

El rol es de **solo lectura**, pero la fuga de usuarios, correos, roles y facturas
ya es un impacto real: datos personales accesibles desde cualquier máquina de la
red. (La transcripción completa está en `docs/capturas/pg-descubrimiento.txt`.)

### Mitigación

- Quitar el bloque `ports` del servicio `db` (o limitarlo a `127.0.0.1:5432:5432`).
- Bloquear el puerto 5432 en el firewall del host.
- Eliminar el rol `admin` débil y usar contraseñas fuertes guardadas en `.env`.

---

## 5. La cadena completa: PG → XSS

Las dos vulnerabilidades se potencian entre sí. Un atacante que solo conoce la IP
del objetivo puede llegar hasta el robo de credenciales así:

1. **`nmap`** descubre el puerto 5432 abierto (VULN-PG-01).
2. Entra como `admin` / `1234` y **lee la tabla `users`**, obteniendo el correo y
   el `password_hash` del vendedor.
3. **Crackea** ese hash (contraseña débil) y consigue el acceso de vendedor.
4. Inicia sesión como vendedor y **planta el XSS** (VULN-XSS-01) en el nombre de
   un producto.
5. Cuando un comprador abre su factura, el formulario falso **roba su contraseña**.

Así, la exposición de la base de datos entrega el acceso que la inyección necesita,
y una sola IP termina convirtiéndose en el robo de credenciales de los usuarios.

---

## 6. Resumen de mitigaciones

Para entregar una versión **sin** vulnerabilidades: restaurar el escape en la
factura y la CSP estricta, eliminar las rutas y el script de laboratorio, dejar de
publicar el puerto 5432, eliminar el rol `admin` débil y usar contraseñas fuertes.
En este proyecto las vulnerabilidades se mantienen a propósito, documentadas con
los identificadores `VULN-XSS-01` y `VULN-PG-01` en el código.

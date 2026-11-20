## Vulnerabilidades implementadas

Este proyecto incluye dos vulnerabilidades controladas, una a nivel de código y otra a nivel de servidor, según la lista aprobada por el docente. Ambas son deliberadas, están documentadas en el código con su identificador y se pueden reproducir en el laboratorio. No deben aparecer en la versión estable de `develop`; viven en la rama `vulnerabilidades-final`.

### VULN-XSS-01: XSS almacenado en la factura del comprador

- **Categoría:** a nivel de código de la aplicación (Cross-Site Scripting almacenado, con robo de credenciales mediante formulario falso).
- **Ubicación:**
  - `mercadolab/templates/invoice.html`, celda del nombre del artículo (identificador `VULN-XSS-01` en un comentario).
  - `mercadolab/__init__.py`, cabecera `Content-Security-Policy`, que permite scripts en línea (`'unsafe-inline'`) para que el ataque pueda ejecutarse.
  - `mercadolab/__init__.py`, rutas `/__lab/captura` y `/__lab/capturas`, que reciben y muestran lo capturado (solo para el laboratorio).
  - `mercadolab/static/xss-captura.js`, script que dibuja el formulario falso.
- **Cómo se introdujo:** el nombre del artículo se muestra con el filtro `|safe`, que desactiva el escape automático de Jinja. El nombre llega desde `products.name` (validado solo por longitud en `mercadolab/products.py`), se copia en `order_items.name` al confirmar la compra en `mercadolab/buyer.py` y se renderiza sin escapar en la factura. La política CSP se relajó para permitir scripts en línea. El resto de la aplicación (catálogo, panel y perfil) sigue escapando el contenido.
- **Explotación:**
  1. Iniciar sesión como vendedor y crear un producto cuyo nombre contenga HTML activo. El nombre debe cargar el script del laboratorio:
     ```
     <img src=x onerror="s=document.createElement('script');s.src='/static/xss-captura.js';document.body.append(s)">
     ```
  2. Iniciar sesión como comprador, agregar el producto al carrito y completar la compra.
  3. Abrir la factura generada en `/invoices/<id>`. Aparece un cuadro falso de "Tu sesión expiró" que pide correo y contraseña.
  4. Al ingresar los datos, el script los envía a `/__lab/captura`. El cuadro desaparece y la víctima no ve un error.
  5. Consultar lo capturado en `/__lab/capturas`. Ese es el resultado de la explotación.
- **Verificación:** en la versión sin vulnerabilidad, la factura muestra el nombre como texto (`&lt;img src=x ...`), no se ejecuta ningún script y no aparece el cuadro falso.
- **Por qué no se roba la cookie de sesión:** la cookie de sesión tiene la marca `HttpOnly`, así que JavaScript no puede leerla. Por eso el ataque captura la contraseña mediante engaño, que es el vector realista de esta vulnerabilidad.
- **Mitigación recomendada:** eliminar `|safe` de la plantilla y mantener el escape automático de Jinja. Restaurar la CSP sin `'unsafe-inline'`, eliminar las rutas `/__lab/*` y el archivo `xss-captura.js`. Además, validar el nombre del producto con una lista de caracteres permitidos.

### VULN-PG-01: PostgreSQL expuesto en la red del laboratorio

- **Categoría:** a nivel de servidor (puerto abierto innecesario y cuenta débil expuesta).
- **Ubicación:**
  - `docker-compose.yml`, servicio `db`, con la línea `ports: "5432:5432"`.
  - Configuración de acceso de PostgreSQL (`pg_hba.conf` dentro del contenedor), con una regla que permite la red local `192.168.0.0/24` con contraseña.
- **Cómo se introdujo:** el servicio de base de datos publica el puerto 5432 en todas las interfaces del host, y la cuenta de solo lectura usa una contraseña débil. En una instalación correcta, PostgreSQL solo debe ser accesible desde el servicio `web` a través de la red interna de Docker.
- **Explotación:**
  1. Desde otra máquina de la red del laboratorio, conectarse a la IP del host en el puerto 5432 con la cuenta `lectura_lab`:
     ```
     psql -h 192.168.0.7 -U lectura_lab -d mydb -c "SELECT * FROM usuarios;"
     ```
  2. La contraseña de `lectura_lab` es débil y puede obtenerse con fuerza bruta o un diccionario de contraseñas comunes (por ejemplo, con `hydra`).
  3. La consulta se realiza desde fuera de la VM, sin pasar por la aplicación web.
  4. Aplicar la restricción de red (regla de firewall que bloquea el puerto 5432 fuera del host). Repetir la conexión y verificar que ya no es posible.
- **Mitigación recomendada:** quitar el bloque `ports` del servicio `db`, o limitar la publicación a `127.0.0.1:5432:5432`. Bloquear el puerto en el firewall del host. Usar una contraseña fuerte, guardada en un `.env` local que no se versiona, y quitar la regla de `pg_hba.conf` para la red local.

### Pasos de preparación de la prueba de PostgreSQL

Estos comandos crean la cuenta de solo lectura y la tabla de usuarios de prueba en la base `mydb`. Ejecútalos en el contenedor `db` como el usuario `mercadolab`:

```sql
CREATE ROLE lectura_lab LOGIN PASSWORD '[contraseña débil del laboratorio]';
CREATE TABLE IF NOT EXISTS usuarios (id SERIAL PRIMARY KEY, valor TEXT);
INSERT INTO usuarios (valor) VALUES ('usuario de prueba 1'), ('usuario de prueba 2');
GRANT CONNECT ON DATABASE mydb TO lectura_lab;
GRANT USAGE ON SCHEMA public TO lectura_lab;
GRANT SELECT ON usuarios TO lectura_lab;
```

Si la tabla ya existía con el nombre anterior `registros_prueba`, renómbrala con `ALTER TABLE registros_prueba RENAME TO usuarios;`.

Para que la conexión desde otra máquina sea aceptada, agrega una regla al inicio de `pg_hba.conf` (la ruta se obtiene con `SHOW hba_file;`):

```
host mydb lectura_lab 192.168.0.0/24 scram-sha-256
```

Después recarga la configuración con `SELECT pg_reload_conf();`.

En el host Windows, para permitir la conexión entrante al puerto 5432 durante la prueba, usa PowerShell como administrador:

```
New-NetFirewallRule -DisplayName "PG lab" -Direction Inbound -LocalPort 5432 -Protocol TCP -Action Allow -Profile Any
```

Para cerrar el acceso al terminar la prueba:

```
Remove-NetFirewallRule -DisplayName "PG lab"
```

La contraseña de `lectura_lab` se define localmente y no se guarda en el repositorio.

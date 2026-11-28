# MercadoLab

Aplicación web de comercio (tienda de objetos coleccionables) construida como
**proyecto académico de seguridad**: una aplicación funcional con **dos
vulnerabilidades controladas e intencionales**, para practicar su explotación en
un laboratorio.

- **Stack:** Python 3.11, Flask/Jinja2, PostgreSQL con Psycopg 3 (SQL directo, sin
  ORM), gunicorn. Despliegue con Docker Compose.
- **Estado:** integrado en `develop` y `main`, con las dos vulnerabilidades
  implementadas y la suite de pruebas en verde (46 pruebas).

```mermaid
flowchart LR
    Navegador -->|:8000| Web[Servicio web: Flask + gunicorn]
    Web --> Jinja2
    Web -->|red interna| DB[(Servicio db: PostgreSQL)]
    Otra[Otra máquina de la red] -->|:5432 expuesto| DB
```

## Puesta en marcha (Docker)

```sh
git clone https://github.com/pamelalexndra/segu.git
cd segu
cp .env.example .env            # definir SECRET_KEY y POSTGRES_PASSWORD; dejar POSTGRES_DB=mydb
docker compose up -d --build
```

La aplicación queda en `http://localhost:8000`. La base se inicializa sola con el
esquema y los datos de `database/` (incluido el rol vulnerable de PostgreSQL).

**Cuentas de prueba:**

- Vendedor: `seller@demo.invalid` / `vendedor123`
- Comprador: `buyer@demo.invalid`
- Admin: `admin@demo.invalid`

La contraseña del vendedor es débil a propósito (ver vulnerabilidades).

## Vulnerabilidades implementadas

Dos vulnerabilidades controladas, una a nivel de código y otra a nivel de
servidor. Están documentadas en el código con su identificador y explicadas paso
a paso, con capturas, en el **[playbook](docs/PLAYBOOK.md)** (también en
[PDF](docs/PLAYBOOK.pdf)) y en la
[sección de vulnerabilidades](docs/README_seccion_vulnerabilidades.md).

- **VULN-XSS-01 — XSS almacenado en la factura.** El nombre de un producto se
  renderiza con el filtro `|safe` en `invoice.html` (sin escapar) y la CSP permite
  scripts en línea. Un vendedor malicioso planta un payload en el nombre del
  producto; cuando un comprador abre su factura, un formulario falso de "sesión
  expirada" roba su contraseña.

- **VULN-PG-01 — PostgreSQL expuesto con rol débil.** `docker-compose.yml` publica
  el puerto `5432` al host y `schema.sql` crea el rol `admin` con la contraseña
  `1234` y permisos de solo lectura. Cualquier máquina de la red puede conectarse y
  leer los datos sin pasar por la aplicación.

Las dos se **encadenan**: leyendo la tabla `users` por el PostgreSQL expuesto se
obtiene el acceso de vendedor que el XSS necesita. Detalle completo en el playbook.

## Estructura del proyecto

- `mercadolab/__init__.py`: factoría de la app, hooks comunes (CSP, CSRF) y
  registro de Blueprints.
- `mercadolab/db.py`, `security.py`, `validation.py`, `cli.py`: conexión, permisos,
  validación y semillas.
- `mercadolab/auth.py`, `catalog.py`: autenticación y catálogo.
- `mercadolab/buyer.py`: carrito, checkout y facturas (contiene VULN-XSS-01 en la
  factura).
- `mercadolab/seller.py`, `products.py`: inventario, formularios y productos.
- `mercadolab/admin.py`: usuarios y panel de administración.
- `mercadolab/templates/`, `static/`: interfaz, sin CDN. Incluye el script de
  laboratorio del XSS.
- `database/`: `schema.sql` (DDL + rol vulnerable) y `seed.sql` (datos de prueba).
- `docs/`: playbook, sección de vulnerabilidades y evidencia (`capturas/`).
- `tests/`: pruebas de rutas, contratos e integración con PostgreSQL.
- `docker-compose.yml`, `Dockerfile`: despliegue (el `db` publica 5432, VULN-PG-01).

## Pruebas

```sh
python -m pytest -q
```

Sin base de datos corre las pruebas de rutas y contratos (el resto se omite). Para
la integración completa, provisionar una base `mercadolab_test` aislada, importar
esquema y semillas, y ejecutar con `RUN_DB_TESTS=1` y `PGDATABASE=mercadolab_test`
(con `PGHOST` en loopback). La suite completa son **46 pruebas**.

## Modelo de ramas

- `develop`: rama de integración del equipo.
- `main`: entrega final (mismo contenido que `develop`).
- Las vulnerabilidades son parte de la entrega y están integradas en ambas.

## Seguridad (lo que sí está protegido)

Fuera de las dos vulnerabilidades deliberadas, la aplicación mantiene: CSRF en
peticiones POST, hash de contraseñas con Werkzeug, consultas parametrizadas,
autorización en el servidor, escape de Jinja en el resto de las páginas, cookie de
sesión `HttpOnly`, e imágenes reescritas como PNG.

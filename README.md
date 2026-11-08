> Decisi?n vigente (2026-11-07): MercadoLab es una tienda de juguetes coleccionables. PostgreSQL/Psycopg 3 y cinco Blueprints ya est?n presentes; su aceptaci?n requiere las pruebas registradas en ESTADO_FINAL. El dise?o existente es provisional: no redise?ar ni sustituir CSS hasta recibir enlace y nodos Figma aprobados. El reparto fijo de cinco integrantes prevalece sobre instrucciones hist?ricas.

# MercadoLab

Base colaborativa para cinco integrantes: Python 3.11+, Flask/Jinja2, PostgreSQL con Psycopg 3 y SQL directo sin ORM. Recursos visuales locales y compras ficticias. Despliegue objetivo: Debian 13 en VM aislada, Nginx y Gunicorn. La aprobación docente sigue pendiente.

La migración de código y separación por dominios están aplicadas. **La base todavía no está aceptada para integración: faltan dependencias offline, PostgreSQL real y ejecución de pytest.** Ver [estado y evidencia](docs/ESTADO_FINAL.md), [contratos](docs/CONTRATOS.md) y [reparto de cinco integrantes](docs/TAREAS_EQUIPO.md). Los módulos comerciales conservan su condición de borrador.

```mermaid
flowchart LR
    Navegador --> Nginx --> Gunicorn --> Flask
    Flask --> Jinja2
    Flask --> Psycopg3 --> PostgreSQL
    Flask --> ArchivosLocales
```

## Estructura y propiedad

- `mercadolab/__init__.py`: factoría, hooks comunes y registro de Blueprints.
- `db.py`, `security.py`, `validation.py`, `cli.py`: conexión, permisos, validación y semillas comunes; coordinación.
- `auth.py`, `catalog.py`: autenticación y catálogo base; coordinación.
- `buyer.py`: carrito, checkout y facturas; responsable comprador.
- `seller.py`, `products.py`: inventario, formularios y servicio de imágenes/productos; responsable vendedor. El administrador consume estas rutas compartidas; coordinar cambios del contrato.
- `admin.py`: usuarios y panel de administración; responsable administrador.
- `templates/`, `static/`: interfaz y tokens reutilizables, sin CDN.
- `database/`: DDL PostgreSQL y categorías. `CREATE TABLE IF NOT EXISTS` no migra instalaciones anteriores.
- `tests/`: rutas con dobles, infraestructura y pruebas reales opcionales de PostgreSQL.
- `deploy/`: ejemplos y pasos para el responsable de infraestructura; no instalados.

## Preparación

1. Crear entorno: `python3 -m venv .venv`. En Debian activar con `. .venv/bin/activate`; en Python Windows estándar usar `.venv\Scripts\Activate.ps1`. En este anfitrión MSYS la ruta comprobada es `.venv/bin/python.exe` y pip funciona.
2. Instalar offline: `python -m pip install --no-index --find-links wheelhouse -r requirements.txt`. No se incluye `wheelhouse`. Prepararlo en una máquina autorizada de **igual sistema y arquitectura** mediante `python -m pip download -r requirements.txt -d wheelhouse`; copiarlo a la VM. Las ruedas Windows no sirven para Debian. Versiones directas fijadas; cerrar dependencias transitivas y hashes tras una instalación validada es tarea de infraestructura.
3. Provisionar PostgreSQL **dentro de la VM local autorizada** según [deploy/README.md](deploy/README.md): bases ficticias, dueño de esquema y usuario de ejecución separados. Importar con `psql -X -v ON_ERROR_STOP=1 -d mercadolab -f database/schema.sql` y luego `database/seed.sql` como dueño. Los SQL no crean/seleccionan bases; la opción `-d` decide el destino.
4. Definir variables de entorno de `.env.example`: `PGHOST=127.0.0.1`, `PGPORT=5432`, `PGDATABASE=mercadolab`, `PGUSER` y `PGPASSWORD` locales. No hay carga automática de `.env`. `SECRET_KEY` debe ser aleatoria y tener al menos 32 caracteres; generar localmente con `python -c "import secrets; print(secrets.token_hex(32))"` y no guardarla en Git. PowerShell usa `$env:PGDATABASE='mercadolab'`.
5. Establecer `DEMO_PASSWORD` (12 caracteres mínimo) y ejecutar `python -m flask --app mercadolab seed`. El comando crea, si faltan, las categorías ficticias (resueltas por nombre, no por id), cuentas y productos en una sola transacción: ante cualquier error revierte todo, y repetirlo no duplica filas. Cuentas ficticias: `buyer@demo.invalid`, `seller@demo.invalid`, `admin@demo.invalid`. Comparten la contraseña local elegida. El comando no cambia cuentas existentes ni resetea pedidos/stock. Retirar `DEMO_PASSWORD` del entorno al terminar.
6. Ejecutar `python -m flask --app mercadolab run --host 127.0.0.1`. Abrir `http://127.0.0.1:5000`; no habilitar debug ni exposición de red del anfitrión.

No hay migración automática de datos históricos: la base anterior no fue ejecutada ni contiene datos verificados en este entorno. Si aparece una instalación con datos, respaldarla y diseñar una migración explícita antes de tocarla.

## Pruebas

`python -c "import flask, psycopg, PIL, pytest"` verifica imports. `python -m pytest -q` ejecuta rutas de auth/roles y contratos de infraestructura con dobles; no valida SQL real. Las pruebas de integración se omiten salvo configuración explícita.

Para integración, provisionar `mercadolab_test` de forma aislada, importar esquema/categorías, configurar sus variables PG y ejecutar las semillas. Establecer `RUN_DB_TESTS=1` y `PGDATABASE=mercadolab_test`; `PGHOST` debe ser loopback. Ejecutar `python -m pytest -q`. Los tests comprueban esquema, seeds, registro, login y límites de roles reales, ids devueltos y rollback. Las cuentas temporales tienen direcciones aleatorias y se eliminan al terminar; no se vacían tablas. Una interrupción puede dejar cuentas ficticias temporales, a revisar por el operador. Los tests comerciales/concurrencia siguen a cargo de sus responsables.

## Despliegue y recuperación

Ver `deploy/README.md`, ejemplos `nginx.conf` y `mercadolab.service`. No se instalaron servicios ni se verificó red/VM. Nginx y Gunicorn enlazan a loopback. Crear usuario de sistema, `/opt/mercadolab/instance`, permisos y `/etc/mercadolab.env` fuera de Git antes de habilitar systemd en la VM. Usar `COOKIE_SECURE=1` solo con TLS local configurado.

Respaldo: `pg_dump --format=custom --file=backup.dump --dbname=mercadolab` y copia de `instance/uploads/`. Probar recuperación hacia una **base nueva desechable**, creada por operador: `pg_restore --no-owner --no-privileges --dbname=mercadolab_restore backup.dump`; reponer permisos de la cuenta de ejecución. Credenciales mediante entorno o archivo local protegido, sin contraseñas en argumentos. No se ha ensayado recuperación; no se ofrece un reset destructivo automático.

## GitFlow

El repositorio sigue sin commits y `.git` tiene denegaciones de escritura. No se cambiaron permisos ni identidad, ni se crearon ramas/commits, push, merge o PR. El propietario debe habilitar el acceso local antes de distribuir ramas.

Comandos pendientes **para el propietario**, tras revisar `git status --short --ignored` y los archivos públicos:

```sh
git add .gitignore requirements.txt .env.example pytest.ini
git commit -m "chore: bootstrap shared project configuration"
git branch develop
git switch -c feature/core-foundation develop
git add mercadolab database
git commit -m "refactor: migrate PostgreSQL persistence and extract domain blueprints"
git add tests
git commit -m "test: cover shared authentication and PostgreSQL contracts"
git add README.md docs design deploy
git commit -m "docs: define PostgreSQL setup and five-person handoff"
```

Son comandos propuestos, **no commits ya existentes**. Antes de confirmar `docs`, revisar que solo contenga documentación pública; los prompts e instrucciones privados están ignorados. No usar `git add -A` ni añadir archivos ignorados con `-f`.

Después de pruebas y revisión, la integración a `develop` requiere autorización. Solo entonces cada responsable crea su rama desde `develop`: `feature/buyer-checkout`, `feature/seller-inventory`, `feature/admin-crud`, `feature/vm-deployment`. No se crean ramas o contribuciones en su nombre. No hacer push/PR remoto sin permiso.

## Seguridad y límites

CSRF en POST, hash Werkzeug, consultas parametrizadas, autorización en servidor, escape Jinja e imágenes reescritas como PNG. Bajas lógicas preservan instantáneas de facturas. Pendientes: limitación de intentos de login, idempotencia de checkout, paginación, limpieza de imágenes huérfanas y revisión de navegador. No se activaron vulnerabilidades deliberadas; las [candidatas](docs/VULNERABILIDADES.md) siguen pendientes de aprobación docente.

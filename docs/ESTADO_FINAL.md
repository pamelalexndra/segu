# Estado vigente de MercadoLab — 8 de noviembre de 2026

> **Fuente de verdad operativa de esta entrega.** Las secciones que siguen bajo **«Historial de trabajo anterior»** son registros fechados y pueden describir bloqueos que **ya se resolvieron**. No utilizar sus listas antiguas como estado actual.

## Avances comprobados por coordinación

| Frente | Evidencia | Estado |
|---|---|---|
| Git | `main`/`develop` en `023d925`; `feature/core-foundation` en `e015939`, publicado en `origin`; `git push` al día | **Hecho** para commit y ramas; falta PR/merge a `develop` |
| Python y Flask (Windows) | `.venv-win` con Python 3.12; servidor Flask iniciado localmente | **Hecho** en máquina de desarrollo |
| BD PostgreSQL | PostgreSQL 17; `mercadolab` y `mercadolab_test` con 9 tablas cada una; conexión de `mercadolab_app` autenticada | **Hecho** en desarrollo local |
| Datos de desarrollo | Consulta contra `mercadolab`: 3 categorías, 3 usuarios, 4 productos | **Hecho**; doble seed en desarrollo no documentado |
| Pruebas de integración | `PGDATABASE=mercadolab_test`, `RUN_DB_TESTS=1`: **34 passed in 8.30s** | **Hecho** |
| Pruebas sin integración | `RUN_DB_TESTS` ausente: **28 passed, 6 skipped in 5.61s** | **Hecho**, 6 omisiones esperadas |
| Arquitectura | Flask, cinco Blueprints, Psycopg 3, SQL sin ORM | **Implementada**, con validación automatizada de fundación |
| Diseño | Identidad A — Retro-Tech Collector aprobada por coordinación; capturas de exploración y componentes revisadas | **Dirección aprobada**; CSS, handoff y pantallas restantes pendientes |
| Funciones comerciales | Código preliminar de comprador, vendedor, administrador | **Borradores**, falta aceptación de los responsables |
| Infraestructura | Debian/Nginx/Gunicorn/instalación offline y restauración | **Pendiente** del integrante 5 |
| Docente y laboratorio | Resumen de rúbrica disponible, aprobación de stack/vulnerabilidades no acreditada | **Pendiente** de confirmar |

## Próximas acciones bloqueantes para trabajo en paralelo

1. Actualizar y revisar `CONTRATOS.md`, `DECISIONES.md`, `TAREAS_EQUIPO.md` y documentación de instalación, sin publicar secretos ni archivos privados.
2. Completar revisión de autenticación/roles con pruebas y, si es posible, capturas reales de navegador; no confundir pruebas automatizadas de fundación con aceptación de todos los módulos comerciales.
3. Abrir el PR `feature/core-foundation` → `develop`, revisarlo y fusionarlo. **No hay confirmación de que se haya fusionado todavía**.
4. Compartir el repo con los cuatro integrantes y acordar responsables, revisores y ramas creadas **desde `develop` ya actualizado**.
5. Adjuntar el handoff Figma aprobado cuando el agente lo entregue; evitar editar `DESIGN_SYSTEM.md` mientras tanto.
6. Validar fechas y criterios contra el PDF original del docente; confirmar aprobación antes de introducir vulnerabilidades deliberadas. Probar instalación Debian con infraestructura en un entorno aislado.

## Deudas técnicas específicas que siguen abiertas

- `categories.id` no es autoincremental: para creación de categorías por administración se necesita decisión/migración versionada. No modificar bases existentes sin migración revisada.
- `products` carece de unicidad `(seller_id, name)`; idempotencia del seed depende de consulta previa y bloqueo.
- Checkout: pruebas comerciales adicionales de concurrencia, últimos productos, doble compra/idempotencia, facturas y rollback; responsable comprador.
- Restricciones y pruebas de inventario/imágenes, administración, accesibilidad y funcionalidad responsive: responsables por dominio.

---

# Historial de trabajo anterior (registros conservados; **no** representan el estado vigente)

# Corrección de semillas PostgreSQL — 7 noviembre 2026

Registro fechado del 7 de noviembre; los resultados de ese día permanecen como evidencia histórica. El estado vigente está al principio de este documento. Entorno real: Windows, Python 3.12 en `.venv-win`, PostgreSQL 17 en loopback, rol `mercadolab_app`, bases `mercadolab` y `mercadolab_test` (nueve tablas, dueño `mercadolab_owner`).

**Fallo reportado:** `python -m flask --app mercadolab seed` → `psycopg.errors.ForeignKeyViolation: products_category_id_fkey` (category_id=1 inexistente).

**Causa raíz (comprobada sobre la base real, solo lectura):** `cli.py` insertaba productos con `category_id` fijos (1, 2, 3) y suponía que las categorías ya existían; solo las creaba `database/seed.sql`, paso psql separado que no se había ejecutado. En ambas bases `categories` estaba vacía (`users`/`products` = 0). No era un problema de commit ni persistencia: el comando no hacía commit antes del error y la conexión cerrada descartó la transacción, por eso no quedaron usuarios parciales; ese rollback era implícito, no explícito. Problemas asociados: ids fijos podían enlazar productos con una categoría ajena si el id 1 tenía otro nombre; `seed.sql` usaba `ON CONFLICT (id)` y abortaba si el nombre existía con otro id; el producto `Veh?culo a escala` contenía un `?` literal.

**Corrección:**
- `mercadolab/cli.py`: datos demo referenciados por clave natural (nombre de categoría, correo del vendedor). `ensure_category/ensure_user/ensure_product` consultan primero y, si falta, insertan con `RETURNING id`; los productos usan los ids devueltos. Categorías nuevas: `COALESCE(MAX(id),0)+1`, porque `categories.id` no es identidad en el esquema vigente y no se modificó el DDL de bases existentes. `pg_advisory_xact_lock` serializa ejecuciones concurrentes. Una única transacción con `commit` al final y `rollback` explícito ante cualquier error; los errores psycopg se informan como `Semillas revertidas, no se guardó ningún cambio`. Una cuenta demo existente con otro rol o inactiva aborta sin modificarla. Corregido `Vehículo a escala`.
- `database/seed.sql`: `ON CONFLICT DO NOTHING` (id o nombre); pasa a ser opcional.
- `README.md`, `deploy/README.md`: el seed crea las categorías faltantes; requiere `INSERT` en `categories` (ya otorgado).
- Pruebas nuevas: `tests/test_seed.py` (7, sin base: ids que empiezan en 41/500/900 con categoría ajena en id 1, doble ejecución, cuenta con rol distinto, commit único, rollback ante FK, contraseña demo). `tests/test_integration.py` (+3, PostgreSQL real: comando real ejecutado dos veces, ids altos no consecutivos dentro de una transacción revertida, fallo `CheckViolation` sin datos parciales).
- Sin `TRUNCATE`, `DROP`, reinicio de secuencias ni cambios de esquema. Módulos comerciales y diseño sin tocar.

**Evidencia ejecutada en esta sesión:**

| Comando | Resultado |
|---|---|
| `.venv-win/Scripts/python.exe -m pytest -q` | 28 passed, 6 skipped |
| `RUN_DB_TESTS=1 PGDATABASE=mercadolab_test .venv-win/Scripts/python.exe -m pytest -q` | 34 passed |
| `PGDATABASE=mercadolab_test python -m flask --app mercadolab seed` (dos veces más) | `Nuevas filas: 0 categorías, 0 usuarios, 0 productos` |
| Consulta de verificación en `mercadolab_test` | 3 categorías, 3 usuarios (buyer/seller/admin), 4 productos con su categoría por nombre; 0 filas de fixtures residuales; UTF8 correcto |

`mercadolab_test` contiene ahora las semillas ficticias documentadas. **No se ejecutó el seed en `mercadolab`** (base de desarrollo): queda para el equipo con el comando del README. Pendiente: navegador/capturas, VM Debian, Git (sin commits por instrucción).

**Deuda técnica:** `categories.id` sin identidad (alta futura de categorías por administración necesitaría una migración versionada aplicada por el owner). `products` no tiene `UNIQUE(seller_id,name)`; la idempotencia del seed se apoya en consulta previa más bloqueo consultivo. La salida de consola Windows puede mostrar `�` en acentos; los datos se guardan correctamente en UTF8.

---

# Auditor?a de continuaci?n ? 7 noviembre 2026

Estado **histórico al 7 de noviembre**: la base aún no había superado los bloqueos descritos. Consultar el encabezado del 8 de noviembre para el estado vigente.

Documentos solicitados encontrados, incluida r?brica original `Definici?ndelProyecto.pdf`. Se ley? su resumen `docs/REQUISITOS.md`; el cotejo del PDF original queda pendiente, no se presenta como realizado. Seis vistas y tres roles existen como rutas; VM Linux, instalaci?n en 30 minutos y vulnerabilidades aprobadas requieren evidencia posterior.

| M?dulo / evidencia real | Estado |
|---|---|
| `db.py:get_db/query/execute/insert`, schema y seed PostgreSQL | Provisional sin probar contra servidor |
| `__init__.py:create_app`, cinco Blueprints | Implementado, no probado funcionalmente |
| `auth.py:register/login/logout`, `security.py:roles` | Provisional sin probar; hash Werkzeug, rol buyer fijo, sesi?n limpiada |
| `buyer.py:checkout/invoice` | Fuera del alcance comercial; borrador conserva transacci?n y filtro propietario |
| `seller.py:product_edit/product_delete`, `products.py:write_product` | Fuera del alcance comercial; propiedad comprobada localmente, a?n sin helper centralizado |
| `admin.py`, plantillas de gesti?n | Fuera del alcance comercial; no aceptado |
| `deploy/` | Ejemplos, VM y pruebas ausentes; integrante 5 |
| Dise?o | Provisional preservado, Figma aprobado ausente |
| GitFlow | Bloqueado: main sin commits, ACL .git con Deny Write/Delete |

Cambios de esta continuaci?n: CSRF cubre todos los m?todos inseguros y compara bytes UTF-8 para rechazar tokens Unicode con 400; tests negativos a?adidos. Semillas nuevas orientadas a juguetes, sin actualizar ni borrar productos hist?ricos. Decisiones vigentes a?adidas a CLAUDE, README, contratos, tareas y gu?a visual; no se modific? CSS. No se terminaron m?dulos comerciales.

Validaciones ejecutadas: Python 3.11.9 en `.venv/bin/python.exe`, pip 24.0; `pytest -q` no ejecut? suite por `No module named pytest`; import conjunto fall? por Flask ausente; compileall termin? sin errores (solo sintaxis). B?squeda runtime/schema/requirements de PyMySQL, AUTO_INCREMENT, ON DUPLICATE, SQLAlchemy y Flask-Security sin coincidencias. `where.exe psql` no encontr? cliente. No hubo conexi?n PostgreSQL ni prueba HTTP localhost. Instalaci?n pip inicial bloqueada por socket WinError 10013; se solicit? escalaci?n y comenz? descarga, sin instalaci?n completa verificada al registrar esta secci?n.

Git: `git ls-files` vac?o, archivos p?blicos sin seguimiento, main sin commits ni ramas locales creadas; remoto origin configurado. ACL inspeccionada, no modificada. `.claude/settings.json` desactiva atribuci?n commit/pr. No commits, push, merge ni PR reales. CLAUDE permanece ignorado por pol?tica existente. No se alter? identidad Git.

Pendientes centrales: instalar dependencias compatibles con este Python MSYS (Pillow intenta compilar desde fuente), proveer PostgreSQL local aislado, ejecutar suite e integraci?n, centralizar propiedad sin cambiar reglas comerciales y revisar errores de registro no reveladores. No hay evidencia de datos hist?ricos migrados. Las instrucciones de bootstrap y preparaci?n de PR a develop del README siguen pendientes; permisos deben ser resueltos por propietario, sin forzarlos.

Continuidad por responsable: 1 completa bloqueos centrales y valida auth/CSRF/roles; 2 acepta checkout y concurrencia; 3 acepta inventario/im?genes y propiedad; 4 acepta CRUD/permisos; 5 provee PostgreSQL y VM offline, prueba instalaci?n/restauraci?n. Consultar matriz de rutas y helpers de CONTRATOS y criterios de TAREAS_EQUIPO antes de comenzar. Ning?n m?dulo comercial est? aceptado. Vulnerabilidades deliberadas siguen inactivas.

---

# Estado de la base común — transición PostgreSQL

Fecha de sesión: 5 de noviembre de 2026. Equipo: cinco integrantes; nombres reales 2–5 pendientes. Alcance: coordinación/base común; módulos comerciales del resto del equipo siguen siendo borradores.

**Resultado:** código adaptado a PostgreSQL/Psycopg 3 y rutas separadas en cinco Blueprints. **No se acepta todavía como base funcional comprobada:** imports y pytest bloqueados por dependencias ausentes; PostgreSQL real no disponible; Git sin escritura. No hay pruebas funcionales ni integración declaradas PASS.

## Cambios aplicados

- `requirements.txt`: sustituido el driver anterior por `psycopg[binary]==3.2.10`. Dependencias directas fijadas; falta resolver transitivas/hashes y ruedas Debian verificadas.
- `mercadolab/db.py`: conexión por contexto con Psycopg 3, `dict_row`, parámetros separados, `autocommit=False`, timeout. Variables `PGHOST/PGPORT/PGDATABASE/PGUSER/PGPASSWORD` en `.env.example`. No hay uso de secretos reales ni carga automática de `.env`.
- Contrato interno: `execute` devuelve filas afectadas; nuevo `insert` exige `RETURNING id`. Productos, pedidos y facturas usan ids explícitos. Consultas adaptadas a booleanos, `ON CONFLICT` e `ILIKE` para conservar búsqueda sin distinción de mayúsculas. Checkout mantiene locks ordenados y commit/rollback; se elimina el método de driver `begin()` en favor de transacción implícita Psycopg. No se implementó idempotencia ni se verificó concurrencia.
- `database/schema.sql`: nueve tablas, identidades, BOOLEAN, CHECK de roles, DECIMAL y TIMESTAMPTZ; conserva relaciones e instantáneas históricas. SQL no crea ni selecciona base: destino mediante `psql -d`. `database/seed.sql` y `cli.py` adaptados; semillas por conflicto de categoría/email y detección de producto existente. No se verificó idempotencia real ni concurrencia de semillas.
- `auth.py`, `catalog.py`, `buyer.py`, `seller.py`, `admin.py`: Blueprints independientes. `products.py`: servicio compartido de productos/imágenes; `security.py`, `validation.py`: helpers comunes. `cli.py`: comando seed independiente. Factoría mantiene configuración y hooks, sin rutas comerciales concentradas.
- Nombres anteriores de `url_for` conservados con alias de construcción, sin duplicar despacho. `request.endpoint` ahora incluye namespace del Blueprint, registrado en `CONTRATOS.md`. Rutas públicas, roles, templates y diseño no se cambiaron.
- Tests adaptados al nuevo driver y módulos. Nuevos casos de factoría sin conexión, alias URL, helpers de escritura, cierre de conexión y errores 409/503. Integración opcional prepara cuentas ficticias aleatorias para registro/login/roles reales, comprueba esquema/semillas, ids y rollback; solo contra loopback con `PGDATABASE=mercadolab_test*` y `RUN_DB_TESTS=1`.
- `deploy/mercadolab.service`: dependencia PostgreSQL. `deploy/README.md`: preparación VM, roles owner/app separados, permisos mínimos, importación, validación y recuperación propuestas. `README.md`, contratos, decisiones, plan de migración y reparto actualizados con límites y procedimientos.
- `.gitignore`: mantiene exclusión de instrucciones privadas y añade los nuevos documentos de prompt/transición. No se publicaron instrucciones privadas, secretos ni metadatos de autoría automática.

## Evidencia exacta de esta sesión

Los comandos siguientes se ejecutaron localmente. La salida de compilación no se usa como sustituto de pruebas.

| Comando / inspección | Resultado |
|---|---|
| `py -0p` con launcher local | `No installed Pythons found!` |
| `C:/msys64/mingw64/bin/python.exe -m venv .venv` | Entorno creado, con `bin/`, `lib/`, `include/` y `pyvenv.cfg` |
| `.venv/bin/python.exe --version` | `Python 3.11.9` |
| `.venv/bin/python.exe -m pip --version` | `pip 24.0` dentro de `G:/segu/.venv/lib/python3.11/site-packages` |
| `.venv/bin/python.exe -m pip install --no-index --find-links=wheelhouse -r requirements.txt` | Falló: wheelhouse no existe, `Could not find a version that satisfies the requirement Flask==3.1.2`, `No matching distribution found for Flask==3.1.2`. No se contactó índice ni se instaló paquete. Gunicorn omitido por plataforma Windows. |
| Inspección local de caché pip | No proporciona el conjunto requerido de Flask/pytest/Psycopg ni versiones completas; no se extrajeron ni instalaron ruedas alternativas |
| `.venv/bin/python.exe -m compileall -q mercadolab tests` | Sin errores de compilación, también tras los últimos cambios; **solo sintaxis** |
| `.venv/bin/python.exe -c "import flask, psycopg, PIL, pytest"` | `ModuleNotFoundError: No module named 'flask'`; no se validan imports restantes por detenerse en el primero |
| `.venv/bin/python.exe -m pytest -q` | `No module named pytest`; suite no ejecutada, cero resultados PASS atribuibles |
| `where.exe psql` | No se encontró ejecutable; tampoco se encontró directorio estándar PostgreSQL ni variables PG configuradas. No se conectó ni importó SQL. |
| `rg -n 'pymysql\|MariaDB\|mysql\|lastrowid\|ON DUPLICATE\|INSERT IGNORE\|InnoDB\|AUTO_INCREMENT\|active=[01]\|DB_HOST\|DB_NAME\|\.begin\(' mercadolab database tests deploy requirements.txt .env.example README.md` | Sin coincidencias en revisión final. Búsqueda estática, no prueba de SQL. |
| `git check-ignore` sobre instrucciones privadas, prompt, paquete de transición y entorno virtual | Todos excluidos correctamente |
| `git diff --check` | Sin salida; archivos nuevos siguen sin seguimiento, por lo que no verifica su diff completo |

No se ejecutaron navegador/capturas, importación PostgreSQL, instalación de servicios, prueba VM, backup/restauración, puertos, firewall, concurrencia o pruebas comerciales. No se descargaron paquetes, usaron servicios externos ni activaron vulnerabilidades.

## Bloqueo Git y distribución de ramas

`git branch --show-current` devuelve **main**. `git log -1 --oneline` confirma que no tiene commits. Estado: todos los archivos públicos preparados siguen sin seguimiento. No hay últimos commits que reportar.

Inspección de ACL con `Get-Acl .git`: reglas **Deny Write/Delete** para identidades del entorno. No se encontró `HEAD.lock` existente; el error histórico consiste en no poder crearlo, no en un lock obsoleto que debamos borrar. Conforme a la instrucción vigente, no se reintentó crear ramas sin resolver permisos, ni se alteraron ACL con privilegios. No hubo commits en main, cambios de identidad, push, merge o PR.

Pendiente del propietario: habilitar escritura local de Git. README contiene comandos concretos para bootstrap mínimo en `main`, `develop` y `feature/core-foundation`, con commits propuestos por grupo y sin archivos privados. Son instrucciones pendientes, no historia fabricada. Las ramas de compañeros se crearán desde `develop` **después de validar y revisar la base**, sin atribuirles trabajo previo. No se puede distribuir una rama base aceptada todavía.

## Entrega de módulos

`docs/TAREAS_EQUIPO.md` mantiene el reparto acordado de cinco personas, criterios y archivos propios. Comprador: `buyer.py` y vistas de carrito/factura. Vendedor: `seller.py`, `products.py`, formulario de productos. Administración: `admin.py`, formulario de usuarios y consumo del servicio de productos. Infraestructura: `deploy/` y evidencias VM. `manage.html` y cambios de esquema son puntos compartidos que requieren coordinación.

Los borradores comerciales se trasladaron y adaptaron; no se completaron funciones pendientes de sus responsables. Siguen pendientes pruebas comerciales, concurrencia, idempotencia de checkout, límite de cookie/carrito, limpieza de imágenes huérfanas, métricas vendedor, paginación, mensajes por campo y recuperación de formularios. Auth aún necesita limitación de intentos y validación consistente de correo. Colecciones/garantías solo tienen tablas.

## Siguiente paso operativo

1. Proporcionar `wheelhouse` autorizado compatible con el Python/sistema que ejecutará pruebas; repetir instalación offline e imports. Para Debian preparar ruedas en Debian/arquitectura equivalente, no reutilizar binarios Windows.
2. Responsable de infraestructura: provisionar PostgreSQL ficticio en loopback dentro de VM autorizada, siguiendo `deploy/README.md`; separar dueño del esquema y usuario de ejecución. Importar esquema y categorías, ejecutar `python -m flask --app mercadolab seed` con contraseña demo local; repetir para `mercadolab_test`.
3. Ejecutar `python -m pytest -q`; luego con variables PG de test y `RUN_DB_TESTS=1` repetir. Corregir fallos reales, registrar conteos/salidas y comprobar semillas repetidas. Las pruebas de stock/concurrencia siguen asignadas al comprador.
4. Arrancar app solo en loopback y comprobar las seis vistas y roles; revisar diseño a 375/768/1440 y guardar capturas reales en `design/`.
5. Resolver permisos Git con propietario, confirmar cambios por bloques en `feature/core-foundation`, revisar y autorizar integración a develop; entregar los cuatro módulos con nombres reales/asignaciones confirmados.

## Contexto histórico y decisiones pendientes

La sesión anterior dejó base con motor anterior sin imports funcionales ni pytest, sin DB ni navegador, y un intento de rama fallido por permisos de `.git/HEAD.lock`. La decisión posterior de PostgreSQL se había documentado sin aplicarla; **esta sesión sí aplica cambios de código**, pero no demuestra ejecución PostgreSQL. No existe evidencia de datos históricos que migrar; no tocar una instalación existente sin inventario/respaldo y plan específico.

Siguen pendientes aprobación docente de Flask y candidatas de laboratorio, cotejo con rúbrica original no disponible, red de laboratorio e instalación en 30 minutos. Las propuestas de SQLi de segundo orden, IDOR de reporte y MIME aislado continúan únicamente documentadas y sin activar. No se hicieron cambios privilegiados en el anfitrión.

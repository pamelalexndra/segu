> **Actualizado 2026-11-08:** se mantiene el contrato técnico; la fundación fue verificada localmente con PostgreSQL y 34 pruebas, pero los módulos comerciales siguen pendientes de aceptación. La identidad Figma A está aprobada; su implementación CSS/Jinja2 permanece pendiente del handoff.

# Contratos de integración — MercadoLab / PostgreSQL

**Estado comprobado (8 nov 2026):** PostgreSQL 17 local y Psycopg 3 funcionales; nueve tablas por base; `mercadolab_app` autenticado; pruebas de fundación e integración: `34 passed` en `mercadolab_test`. La aplicación se inició con Flask. Esta evidencia **no sustituye** pruebas comerciales de checkout, concurrencia, administración e inventario a cargo de cada responsable.

Estado: contratos iniciales revisables. Ningún módulo comercial se considera aceptado sin sus pruebas reales. No hay API JSON; formularios HTML renderizados por Jinja2. Todos los POST requieren campo `csrf` del token de sesión. Sin token: 400. Sin sesión en rutas privadas: redirección a `/login`. Rol incorrecto: 403; objeto ajeno: 404. Validación: 400, integridad SQL: 409, base no disponible: 503.

## Módulos y responsabilidades

`create_app(test_config)` configura sesiones y registra rutas; no crea tablas ni abre conexiones al importarse. `db.get_db()` crea una conexión **psycopg 3** por contexto Flask; `query(sql,args,one=False)` devuelve filas con claves accesibles por nombre, configurando `row_factory=dict_row`. Las operaciones se parametrizan con `%s` y valores separados; no interpolar entradas en SQL.

**Cambio de contrato interno aplicado:** `execute(sql,args)` devuelve filas afectadas; **no** devuelve un id. `insert(sql,args)` exige SQL con `RETURNING id` y devuelve la columna `id` de la fila devuelta. Productos, pedidos y facturas utilizan este helper cuando necesitan la clave. Ningún helper confirma automáticamente: `commit`/`rollback` explícitos por unidad de trabajo; cierre sin confirmar revierte escrituras. Conexión mediante `PGHOST`, `PGPORT`, `PGDATABASE`, `PGUSER`, `PGPASSWORD`, `autocommit=False` y `dict_row`. No se acepta silenciosamente la configuración antigua de conexión.

Rutas separadas en `auth.py`, `catalog.py`, `buyer.py`, `seller.py`, `admin.py`, cada una con su Blueprint. `products.py` contiene el servicio compartido de escritura/imágenes; `security.py` y `validation.py` son comunes. La factoría registra módulos y hooks. `roles` usa el usuario activo consultado por petición; el rol no se acepta desde cookies ni desde registro público.

Los endpoints de despacho ahora tienen namespace (`auth.login`, `catalog.index`, `buyer.invoice`, etc.). Se conservan **todos los nombres anteriores para construir URLs** mediante reglas `build_only` (por ejemplo `url_for('login')`). No hay duplicación de despacho HTTP. `request.endpoint` pasa a ser el nombre con namespace; cualquier hook futuro debe usarlo. Templates y URLs públicas no cambian. Las rutas compartidas de gestión de productos pertenecen al Blueprint seller, admitiendo admin como antes; coordinar cambios entre ambos responsables.

## Endpoints

| Método / ruta | Acceso | Entrada / comportamiento |
|---|---|---|
| GET `/`, `/catalog` | Público | `q`, `category`; listado activo |
| GET `/products/<pid>` | Público | Detalle de producto activo |
| GET `/images/<pid>` | Público | PNG local o SVG de reemplazo |
| GET, POST `/register` | Público | name, email, password; siempre buyer |
| GET, POST `/login` | Público | email, password; regenera sesión y CSRF |
| POST `/logout` | Cualquiera + CSRF | Limpia sesión |
| GET `/buyer` | buyer | Carrito e historial propio |
| POST `/cart/<pid>` | buyer | quantity 0..999; reemplaza cantidad, 0 retira |
| POST `/cart/clear` | buyer | Vacía carrito sin modificar inventario |
| POST `/checkout` | buyer | Transacción, stock bloqueado, factura ficticia |
| GET `/invoices/<iid>` | buyer propietario | Factura con datos históricos |
| GET `/seller` | seller | Inventario propio |
| GET `/admin` | admin | Productos y usuarios; `q` opcional |
| GET, POST `/manage/products/new` | seller, admin | Alta |
| GET, POST `/manage/products/<pid>/edit` | seller propietario, admin | Edición |
| POST `/manage/products/<pid>/delete` | seller propietario, admin | confirm=yes; baja lógica |
| GET, POST `/admin/users/new` | admin | Alta de cualquier rol |
| GET, POST `/admin/users/<uid>/edit` | admin | Edita; password vacía conserva hash |
| POST `/admin/users/<uid>/delete` | admin | confirm=yes; baja lógica y oculta sus productos |

Productos: `name` 1..140, `description` 1..5000, `price` Decimal >0 con dos decimales como máximo, `stock` 0..100000, `category_id` existente. Admin envía `seller_id` activo con rol seller; para vendedor se impone su id de sesión. `image` opcional, PNG/JPEG/WEBP hasta 3 MB y 16 MP; petición total hasta 4 MB. Se reescribe sin metadatos a PNG.

Usuarios: `name` hasta 100, `email` hasta 190 y único, password 12..128 al crear/cambiar. Roles exactos `buyer`, `seller`, `admin`. Registro público ignora rol solicitado. No autoeliminación ni degradación del admin actual; no cambiar vendedor con productos activos a otro rol. El usuario dado de baja no inicia sesión; no se implementó restauración.

## Persistencia y decisiones

Esquema adaptado con identidades `GENERATED BY DEFAULT AS IDENTITY`, `BOOLEAN`, CHECK de roles y fechas `TIMESTAMPTZ`. Precios de producto/item conservan `DECIMAL(10,2)` y total de pedido `DECIMAL(12,2)` (NUMERIC equivalente en PostgreSQL); no se amplió el rango comercial. Categorías mantienen ids explícitos sin secuencia. SQL usa `active=TRUE/FALSE`, `ON CONFLICT` y `RETURNING`. `orders.total`, `order_items.name/price` e `invoices.buyer_name/buyer_email` son instantáneas: editar catálogo o cuenta no debe reescribir compras históricas. `active=FALSE` representa eliminación lógica. Catálogo público filtra activos; administrador lista usuarios eliminados, pero no productos eliminados. El equipo debe decidir si necesita un archivo de productos y restauración.

Checkout conserva bloqueo de filas por id ascendente con `SELECT ... FOR UPDATE`, valida existencias y confirma pedido, stock y factura juntos. Se eliminó la llamada de driver `begin()`; después del rollback de la consulta de sesión, Psycopg inicia la transacción implícita en la primera consulta. Hay commit explícito al finalizar y rollback ante excepción. Falta comprobar atomicidad y concurrencia con PostgreSQL real. El carrito está en cookie firmada y solo contiene ids/cantidades (máximo 100 productos); los precios se leen del servidor. Se requiere comprobar el tamaño máximo práctico de cookie y evaluar carrito persistente antes de aumentar límites. Falta idempotencia de checkout entre peticiones simultáneas; no anunciar garantía contra compras duplicadas.

`collections` y `warranty_documents` solo tienen modelo inicial, sin rutas ni ejecución de documentos. No se ha creado ninguna ruta deliberadamente vulnerable.

**Semillas de desarrollo verificadas:** `mercadolab` contiene 3 categorías, 3 usuarios y 4 productos (conteos observados). `flask seed` utiliza nombre de categoría y correo del vendedor para resolver IDs reales y requiere `DEMO_PASSWORD` de 12+ caracteres; `database/seed.sql` es opcional. En `mercadolab_test` se verificó la idempotencia y el rollback del comando con PostgreSQL real. **No hardcodear IDs** en módulos comerciales. `categories.id` no es autoincremental; coordinar una migración versionada si administración necesita crear categorías.

## Diseño y accesibilidad

**Estado del frontend existente:** plantilla común `base.html`, estilos provisionales en `static/style.css` y SVG local. Conservan la identidad histórica verde/Georgia; **no representan todavía el Figma A aprobado**. El agente de diseño entregará `DESIGN_SYSTEM.md` y `FIGMA_HANDOFF.md` actualizados antes de cambiar CSS y Jinja2. Comprobar la UI implementada a 375/768/1440 px, navegación por teclado y estados de formularios; las capturas de Figma no sustituyen pruebas en navegador. Añadir validación por campo y conservación de valores en los errores.

## Acuerdos de integración para cinco integrantes

- **Integrante 1 (coordinación e integración):** migrar motor a PostgreSQL y separar las rutas en Blueprints antes de trabajo paralelo; conservar el contrato HTTP. Rama `feature/core-foundation`.
- **Integrante 2 (comprador):** `feature/buyer-checkout`, carrito, compra, facturas e historial.
- **Integrante 3 (vendedor):** `feature/seller-inventory`, inventario, imágenes, colecciones (solo si se aprueban como función).
- **Integrante 4 (administrador):** `feature/admin-crud`, gestión de usuarios y productos, roles y moderación.
- **Integrante 5 (infraestructura):** `feature/vm-deployment`, Debian Server, PostgreSQL local, Nginx, Gunicorn, pruebas de instalación y restauración.

Nombres reales de integrantes 2–5 pendientes de confirmar. Ninguna contribución se atribuye por anticipado. Cambios de contrato requieren acuerdo en `develop`, pruebas y PR. No introducir vulnerabilidades deliberadas antes de aprobación docente.

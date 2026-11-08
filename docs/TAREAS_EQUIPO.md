> **Actualizado 2026-11-08:** la fundación técnica pasó las pruebas locales y está en `feature/core-foundation` publicado. Falta revisar documentación e integrar el PR a `develop`; el diseño A está aprobado como identidad, con handoff pendiente.

# Asignación de trabajo — MercadoLab (equipo de 5)

**Decisión de coordinación:** stack **Debian 13 + Flask/Jinja2 + PostgreSQL + Psycopg 3 (SQL directo, sin ORM) + Nginx/Gunicorn**. Cinco Blueprints extraídos; Python/Flask/PostgreSQL y Git validados en el entorno de desarrollo Windows. **La aceptación de la VM Debian, el deployment offline, los módulos comerciales y el PR a `develop` siguen pendientes.**

**Estado del reparto:** cinco responsabilidades **acordadas como plan**; integrantes 2 a 5 pendientes de asociar a nombres reales y aceptar su asignación. **Hay dos commits confirmados de coordinación** (`023d925` inicial, `e015939` fundación); no se ha confirmado PR ni trabajo de los otros integrantes. Las rutas comerciales existentes son borradores, no módulos aceptados.

## Responsables y entregables

| Responsable | Rama principal desde `develop` | Alcance propio | Prueba de aceptación |
|---|---|---|---|
| **1. Coordinación (tú)** | `feature/core-foundation` | PostgreSQL/Psycopg 3, esquema y seeds, base Flask, auth y roles, extracción de Blueprints, contratos compartidos, integración y revisión de PR | App arranca sobre PostgreSQL real; login/registro y los 3 roles comprobados; suite de auth; rutas estables; estructura modular sin cambios entre módulos |
| **2. Comprador — nombre pendiente** | `feature/buyer-checkout` | Carrito, checkout, facturas imprimibles, historial, stock y experiencia del comprador | Pruebas reales de totales, rollback, transacciones y último stock; IDOR denegado en la versión legítima; pruebas positivas y negativas; diseño a 375/768/1440 px |
| **3. Vendedor — nombre pendiente** | `feature/seller-inventory` | Creación, edición y baja lógica de productos, carga de imágenes, inventario, colecciones funcionales si el equipo las aprueba | Solo puede modificar productos propios; validación de stock, precio e imágenes; limpieza de archivos huérfanos; suite de vendedor y capturas |
| **4. Administrador — nombre pendiente** | `feature/admin-crud` | CRUD de usuarios y productos, reglas de roles, moderación y confirmaciones | Pruebas para roles y bajas lógicas; no eliminar/degradar admin actual; integridad de facturas históricas; errores de duplicidad y permisos |
| **5. Infraestructura — nombre pendiente** | `feature/vm-deployment` | Debian Server, PostgreSQL local, Gunicorn/Nginx/systemd, firewall/red aislada, instalación offline, backups y reset | Instalación limpia documentada y cronometrada dentro de 30 minutos; pruebas de servicio/puertos; restauración ensayada con datos ficticios |

**Compartido por los cinco:** documentación, GitFlow, accesibilidad y control de calidad, pruebas de seguridad y playbook. **Vulnerabilidades deliberadas siguen sin implementar** hasta la aprobación del docente. Cuando sean aprobadas, asignar implementación y revisión cruzada en otro acuerdo.

## Secuencia de trabajo y dependencias

1. **Resuelto:** el repositorio permite commits y push; `main`, `develop` y `feature/core-foundation` están publicados. No reescribir el historial ni hacer push forzado.
2. **Resuelto en Windows:** Python 3.12 en `.venv-win`, dependencias instaladas y `pytest` ejecutado. Para Debian aún falta preparar instalación reproducible en VM.
3. **Resuelto en desarrollo local:** esquema de nueve tablas en `mercadolab` y `mercadolab_test`; conexión `mercadolab_app`, permisos y semillas validados. Registrar evidencia en `docs/ESTADO_FINAL.md`.
4. **Resuelto:** cinco Blueprints separados (`auth`, `catalog`, `buyer`, `seller`, `admin`) y pruebas ejecutadas. Mantener los contratos de `docs/CONTRATOS.md`.
5. **Siguiente hito:** completar documentación compartida, abrir y revisar PR `feature/core-foundation` → `develop` y hacer merge. **Solo después** los otros cuatro integrantes crean ramas `feature/*` desde `develop` actualizado, sin editar módulos ajenos salvo acuerdo.
6. Cada persona entrega código + tests + capturas/evidencias + documentación de su módulo, abre PR a `develop` y obtiene revisión de al menos una persona diferente.
7. Integrar, validar en VM, preparar `release/v1.0.0` y fusionar en `main` siguiendo la rúbrica. Usar `hotfix/*` únicamente ante un incidente real de versión liberada.

## Aceptación de la base común (antes de repartir código)

- [x] Repositorio escribible, historial y ramas verificadas (`023d925`, `e015939`, tres ramas remotas).
- [x] Python funcional en Windows, dependencias instaladas y `pytest` ejecutable.
- [x] PostgreSQL local funciona; esquema y semillas verificadas (9 tablas por base; `mercadolab` con 3 categorías, 3 usuarios y 4 productos).
- [x] Auth/roles cuentan con pruebas ejecutadas contra `mercadolab_test` (34 pruebas aprobadas en total). **Falta** revisión manual documentada del flujo en navegador.
- [x] Blueprints separados por dominio; prueba de compatibilidad incluida en la suite ejecutada.
- [x] README y `.env.example` adaptados a PostgreSQL; `PGUSER=mercadolab_app` corregido. La guía de VM requiere prueba real de instalación en Debian.
- [x] Resultados de pruebas registrados: `34 passed` con integración; `28 passed, 6 skipped` sin `RUN_DB_TESTS`.

## Reglas de calidad y límites

- Esquema SQL y contratos HTTP son compartidos: cualquier cambio se solicita y revisa antes de integrarlo.
- Rutas privadas protegidas por servidor; las credenciales, facturas e imágenes de prueba son ficticias.
- No introducir SQLi, IDOR, XSS o fallos del servidor antes de que el docente los apruebe. No comprometer host ni red del laboratorio.
- GitFlow con `main`, `develop`, `feature/*`, `release/*` y `hotfix/*`; commits descriptivos y PR reales.
- Ningún integrante aparece como autor de commits que no realizó; no modificar identidad Git ni incluir atribuciones automáticas.
- El documento describe responsabilidades planificadas, no trabajo ya completado.

## Archivos de entrega y dependencias actuales

| Responsable | Archivos de trabajo propios | Dependencia de inicio |
|---|---|---|
| Coordinación | `mercadolab/__init__.py`, `auth.py`, `catalog.py`, `db.py`, `security.py`, `validation.py`, `cli.py`, `database/`, tests comunes | PR de fundación revisado y fusionado a `develop` para habilitar trabajo paralelo |
| Comprador | `mercadolab/buyer.py`, `templates/buyer.html`, `templates/invoice.html`, nuevo `tests/test_buyer.py` | Contrato de auth y productos, base aceptada en develop |
| Vendedor | `mercadolab/seller.py`, `products.py`, `templates/product_form.html`, nuevo `tests/test_seller.py` | Auth y categorías; acordar cambios del servicio compartido con admin |
| Administrador | `mercadolab/admin.py`, `templates/user_form.html`, nuevo `tests/test_admin.py` | Auth y servicio de productos; `templates/manage.html` compartido con vendedor |
| Infraestructura | `deploy/`, guía instalación/respaldo, evidencias VM | VM autorizada y dependencias offline de Debian |

No editar `__init__.py` para añadir rutas de un dominio: usar su Blueprint. Coordinar `manage.html`, esquema y `products.py` antes de cambios simultáneos. Las responsabilidades de integrantes 2–5 son un plan y no hay contribuciones atribuidas por anticipado. **No distribuir `develop` como fundación integrada** hasta que se revise/fusione el PR.

## Decisiones pendientes para reunión de equipo

1. Confirmar por nombre quién asume los integrantes 2–5.
2. Acordar fecha para entregar cada módulo y responsable de revisión cruzada.
3. Presentar al docente la propuesta de vulnerabilidades: al menos una de código y una de servidor, junto con Flask y PostgreSQL.
4. Decidir si el uso de GitFlow y las acciones `push`/PR remotas serán gestionadas por cada integrante directamente.

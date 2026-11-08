# Decisiones de arquitectura y organización — MercadoLab

**Actualización de coordinación: 8 de noviembre de 2026.** Estado basado en las salidas de consola compartidas por coordinación y las pruebas registradas; las decisiones históricas del 5 de noviembre continúan vigentes salvo donde se indique.

## Arquitectura acordada

- **Producto:** MercadoLab, tienda académica de juguetes coleccionables con datos ficticios.
- **Backend:** Python 3.12, Flask + Jinja2, cinco Blueprints (`auth`, `catalog`, `buyer`, `seller`, `admin`) y SQL directo con Psycopg 3; **sin ORM**.
- **Base de datos:** PostgreSQL 17 en desarrollo Windows. Bases separadas `mercadolab` y `mercadolab_test`, nueve tablas en cada una. Propietario `mercadolab_owner` (NOLOGIN), usuario de aplicación `mercadolab_app` (sin privilegios administrativos). No usar `postgres` como usuario del runtime.
- **Configuración:** variables `PGHOST`, `PGPORT`, `PGDATABASE`, `PGUSER`, `PGPASSWORD`, `SECRET_KEY` y `DEMO_PASSWORD` solo para semillas; `.env.example` no contiene credenciales reales. En una nueva terminal PowerShell deben volver a definirse las variables de sesión.
- **Servidor objetivo:** Debian 13 Server en VM aislada del laboratorio, Nginx + Gunicorn + PostgreSQL. Su implementación y aceptación están **pendientes** y corresponden a infraestructura.
- **Organización:** cinco personas; coordinación lleva fundación, auth, BD y revisión; los otros responsables llevan comprador, vendedor, administración e infraestructura. La asociación de nombres y confirmación de responsabilidades siguen pendientes.
- **GitFlow:** `main`, `develop`, `feature/*`, `release/*` y `hotfix/*`, con PR y revisión cruzada. Las tres primeras ramas existen en GitHub; `main` y `develop` apuntan a `023d925`, `feature/core-foundation` a `e015939`. **No hay evidencia de PR fusionado ni de `develop` integrado todavía.**

## Evidencia comprobada a fecha de actualización

- Python, Flask y Psycopg instalados en `.venv-win`; servidor Flask iniciado localmente.
- PostgreSQL acepta conexión autenticada de `mercadolab_app`; nueve tablas creadas en cada base y permisos concedidos.
- Suite con integración activada contra `mercadolab_test`: **34 passed**. Suite sin `RUN_DB_TESTS`: **28 passed, 6 skipped**.
- En `mercadolab` se verificaron **3 categorías, 3 usuarios y 4 productos**. La doble ejecución de `seed` fue verificada en la base de pruebas; la doble ejecución en la base de desarrollo no está documentada en las salidas más recientes.
- El problema de acceso a `.git` se resolvió en la práctica: se creó el commit local y se publicó la rama con éxito.

## Diseño y seguridad didáctica

- **Diseño seleccionado y aprobado por coordinación:** A — Retro-Tech Collector (azul eléctrico, coral, amarillo, Fraunces/Inter). El agente de Figma sigue encargado de finalizar `DESIGN_SYSTEM.md` y `FIGMA_HANDOFF.md`, además de las pantallas faltantes. **El CSS y las plantillas Flask existentes no han sido reemplazados por esta identidad visual.**
- **Vulnerabilidades deliberadas:** propuestas únicamente; **no se activan** hasta aprobación explícita del docente y acuerdo de contención/roles del equipo.
- **Aprobación docente:** el resumen de requisitos indica que debe aprobar las tecnologías y el planteamiento; no hay constancia aportada de esa aprobación. No tratarla como obtenida.

## Límites de aceptación

- **Fundación técnica:** verificada localmente; pendiente de documentación final, revisión de PR e integración en `develop`.
- **Autenticación:** hay pruebas automatizadas reales de registro/login/roles; falta una revisión manual documentada de la experiencia y capturas si el equipo las necesita.
- **Comprador, vendedor, administrador:** el código existente es un **borrador**, no significa que las funcionalidades comerciales hayan sido aceptadas ni probadas íntegramente.
- **VM Debian y despliegue offline:** no validados.
- **Entregas/rúbrica:** cotejar `docs/REQUISITOS.md` con el PDF original del docente y confirmar fechas/criterios con el equipo.

Fuente de detalle de endpoints y responsabilidades: `docs/CONTRATOS.md`, `docs/TAREAS_EQUIPO.md`. Registro de resultados y pendientes: `docs/ESTADO_FINAL.md`.

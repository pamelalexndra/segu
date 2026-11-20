import hmac
import os
import secrets
from decimal import Decimal
from pathlib import Path
import psycopg
from flask import Flask, abort, g, render_template, request, session
from .db import close_db, get_db, query

def create_app(test_config=None):
    app = Flask(__name__, instance_relative_config=True)
    app.config.update(
        SECRET_KEY=os.environ.get("SECRET_KEY"),
        MAX_CONTENT_LENGTH=4 * 1024 * 1024,
        SESSION_COOKIE_HTTPONLY=True,
        SESSION_COOKIE_SAMESITE="Lax",
        SESSION_COOKIE_SECURE=os.environ.get("COOKIE_SECURE") == "1",
        UPLOAD_FOLDER=str(Path(app.instance_path) / "uploads"),
    )
    if test_config:
        app.config.update(test_config)
    if not app.config["SECRET_KEY"] or len(app.config["SECRET_KEY"]) < 32:
        raise RuntimeError("Configure SECRET_KEY con al menos 32 caracteres.")
    app.teardown_appcontext(close_db)

    @app.before_request
    def security():
        g.user = (
            query(
                "SELECT id,name,email,role FROM users WHERE id=%s AND active=TRUE",
                (session["uid"],),
                one=True,
            )
            if "uid" in session
            else None
        )
        if "uid" in session and not g.user:
            session.clear()
        if "csrf" not in session:
            session["csrf"] = secrets.token_hex(32)
        if request.method not in ("GET", "HEAD", "OPTIONS") and not hmac.compare_digest(
            session["csrf"].encode("utf-8"),
            request.form.get("csrf", "").encode("utf-8"),
        ):
            abort(400, "Formulario caducado. Recarga la página.")

    @app.after_request
    def headers(response):
        response.headers['X-Content-Type-Options'] = 'nosniff'
        response.headers['Content-Security-Policy'] = "default-src 'self'; img-src 'self'; style-src 'self'; script-src 'self' 'unsafe-inline'; object-src 'none'; base-uri 'self'; frame-ancestors 'none'; form-action 'self'"
        response.headers['Referrer-Policy'] = 'same-origin'
        response.headers['Cache-Control'] = 'no-store'
        return response

    @app.context_processor
    def context():
        return {
            "csrf": lambda: session.get("csrf", ""),
            "cart_count": sum(session.get("cart", {}).values()),
        }

    @app.template_filter("money")
    def money(value):
        return f"${Decimal(value):,.2f}"

    @app.errorhandler(ValueError)
    def invalid(error):
        get_db().rollback()
        return render_template("error.html", message=str(error)), 400

    @app.errorhandler(psycopg.IntegrityError)
    def conflict(error):
        get_db().rollback()
        return (
            render_template(
                "error.html",
                message="Datos duplicados o relacionados con otros registros. Revisa la operación.",
            ),
            409,
        )

    @app.errorhandler(psycopg.OperationalError)
    def database_unavailable(error):
        app.logger.error("Database unavailable: %s", type(error).__name__)
        return (
            render_template(
                "error.html", message="El catálogo no está disponible temporalmente."
            ),
            503,
        )

    for code in (400, 403, 404, 413):
        app.register_error_handler(
            code,
            lambda error: (
                render_template("error.html", message=error.description),
                error.code,
            ),
        )

    from . import auth, catalog, buyer, seller, admin
    from .cli import seed

    for module in (auth, catalog, buyer, seller, admin):
        app.register_blueprint(module.bp)
    app.cli.add_command(seed)

    # VULN-XSS-01 (solo laboratorio): recibe lo capturado por el formulario falso inyectado en la factura.
    @app.post('/__lab/captura')
    def lab_capture():
        folder = Path(app.instance_path)
        folder.mkdir(parents=True, exist_ok=True)
        with (folder / 'capturas.log').open('a', encoding='utf-8') as file:
            file.write(f"{request.form.get('email', '')}\t{request.form.get('password', '')}\n")
        return ('', 204)

    @app.get('/__lab/capturas')
    def lab_captures():
        path = Path(app.instance_path) / 'capturas.log'
        return (path.read_text(encoding='utf-8') if path.exists() else 'Sin capturas.', 200, {'Content-Type': 'text/plain; charset=utf-8'})

    # Preserve existing url_for names without duplicating request dispatch.
    for rule in list(app.url_map.iter_rules()):
        if "." in rule.endpoint:
            legacy_endpoint = rule.endpoint.split(".", 1)[1]
            app.add_url_rule(
                rule.rule,
                endpoint=legacy_endpoint,
                methods=rule.methods,
                build_only=True,
            )
    return app

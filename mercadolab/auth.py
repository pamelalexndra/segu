from flask import Blueprint, flash, redirect, render_template, request, session, url_for
from .db import execute, get_db, query
from .validation import text_field
import secrets
from werkzeug.security import check_password_hash, generate_password_hash

bp = Blueprint("auth", __name__)


@bp.route("/register", methods=["GET", "POST"])
def register():
    if request.method == "POST":
        name = text_field("name", 100)
        email = text_field("email", 190).lower()
        if "@" not in email or "." not in email.split("@")[-1]:
            raise ValueError("Correo electrónico inválido.")
        password = text_field("password", 128, 12)
        confirmation = request.form.get("confirm_password", "")
        if password != confirmation:
            raise ValueError("Las contraseñas no coinciden.")
        if not (any(c.isupper() for c in password) and any(c.islower() for c in password)
                and any(c.isdigit() for c in password) and any(not c.isalnum() for c in password)):
            raise ValueError("La contraseña debe incluir mayúsculas, minúsculas, números y símbolos.")
        execute(
            "INSERT INTO users(name,email,password_hash,role) VALUES (%s,%s,%s,'buyer')",
            (name, email, generate_password_hash(password)),
        )
        get_db().commit()
        flash("Cuenta creada. Ya puedes iniciar sesión.")
        return redirect(url_for("login"))
    return render_template("auth.html", registering=True)


@bp.route("/login", methods=["GET", "POST"])
def login():
    if request.method == "POST":
        email = text_field("email", 190).lower()
        password = text_field("password", 128)
        user = query(
            "SELECT * FROM users WHERE email=%s AND active=TRUE", (email,), one=True
        )
        valid = check_password_hash(
            user["password_hash"] if user else generate_password_hash("dummy-password"),
            password,
        )
        if not user or not valid:
            return (
                render_template(
                    "auth.html",
                    registering=False,
                    error="Correo o contraseña incorrectos.",
                ),
                401,
            )
        session.clear()
        session["uid"] = user["id"]
        session["csrf"] = secrets.token_hex(32)
        return redirect(
            url_for(
                {"buyer": "buyer", "seller": "seller", "admin": "admin"}[user["role"]]
            )
        )
    return render_template("auth.html", registering=False)


@bp.post("/logout")
def logout():
    session.clear()
    return redirect(url_for("index"))

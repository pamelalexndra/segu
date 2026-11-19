"""Borrador administrador: aceptación pendiente de su responsable."""

from flask import Blueprint, abort, g, redirect, render_template, request, url_for
from .db import execute, get_db, query
from .security import roles
from .validation import text_field
from werkzeug.security import generate_password_hash

bp = Blueprint("admin", __name__)


@bp.get("/admin")
@roles("admin")
def admin():
    search = "%" + request.args.get("q", "")[:140] + "%"
    return render_template(
        "manage.html",
        mode="admin",
        products=query(
            "SELECT * FROM products WHERE active=TRUE AND name ILIKE %s", (search,)
        ),
        users=query(
            "SELECT id,name,email,role,active FROM users WHERE name ILIKE %s OR email ILIKE %s",
            (search, search),
        ),
    )


@bp.route("/admin/users/new", methods=["GET", "POST"])
@bp.route("/admin/users/<int:uid>/edit", methods=["GET", "POST"])
@roles("admin")
def user_edit(uid=None):
    user = (
        query(
            "SELECT id,name,email,role,active FROM users WHERE id=%s", (uid,), one=True
        )
        if uid
        else None
    )
    if uid and not user:
        abort(404)
    if request.method == "POST":
        name, email, role = (
            text_field("name", 100),
            text_field("email", 190).lower(),
            request.form.get("role"),
        )
        if role not in ("buyer", "seller", "admin") or "@" not in email:
            raise ValueError("Correo o rol inválido.")
        if uid == g.user["id"] and role != "admin":
            raise ValueError("No puedes quitar tu propio rol administrador.")
        if (
            user
            and user["role"] == "seller"
            and role != "seller"
            and query(
                "SELECT id FROM products WHERE seller_id=%s AND active=TRUE LIMIT 1",
                (uid,),
                one=True,
            )
        ):
            raise ValueError(
                "Reasigna o elimina sus productos antes de cambiar el rol."
            )
        if uid:
            execute(
                "UPDATE users SET name=%s,email=%s,role=%s WHERE id=%s",
                (name, email, role, uid),
            )
            if request.form.get("password"):
                execute(
                    "UPDATE users SET password_hash=%s WHERE id=%s",
                    (generate_password_hash(text_field("password", 128, 12)), uid),
                )
        else:
            password = text_field("password", 128, 12)
            confirmation = request.form.get("confirm_password", "")
            if password != confirmation:
                raise ValueError("Las contraseñas no coinciden.")
            if not (any(c.isupper() for c in password) and any(c.islower() for c in password)
                    and any(c.isdigit() for c in password) and any(not c.isalnum() for c in password)):
                raise ValueError("La contraseña debe incluir mayúsculas, minúsculas, números y símbolos.")
            execute(
                "INSERT INTO users(name,email,role,password_hash) VALUES(%s,%s,%s,%s)",
                (name, email, role, generate_password_hash(password)),
            )
        get_db().commit()
        return redirect(url_for("admin"))
    return render_template("user_form.html", user=user)


@bp.post("/admin/users/<int:uid>/delete")
@roles("admin")
def user_delete(uid):
    if uid == g.user["id"]:
        raise ValueError("No puedes eliminar tu propia cuenta.")
    if request.form.get("confirm") != "yes":
        raise ValueError("Confirma la eliminación.")
    if not query("SELECT id FROM users WHERE id=%s", (uid,), one=True):
        abort(404)
    execute("UPDATE users SET active=FALSE WHERE id=%s", (uid,))
    execute("UPDATE products SET active=FALSE WHERE seller_id=%s", (uid,))
    get_db().commit()
    return redirect(url_for("admin"))

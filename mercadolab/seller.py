"""Borrador vendedor; comparte las rutas de producto con administración."""

from flask import Blueprint, abort, g, redirect, render_template, request, url_for
from .db import execute, get_db, query
from .security import roles
from .products import write_product

bp = Blueprint("seller", __name__)


@bp.get("/seller")
@roles("seller")
def seller():
    return render_template(
        "manage.html",
        mode="seller",
        products=query(
            "SELECT * FROM products WHERE seller_id=%s AND active=TRUE", (g.user["id"],)
        ),
    )


@bp.route("/manage/products/new", methods=["GET", "POST"])
@bp.route("/manage/products/<int:pid>/edit", methods=["GET", "POST"])
@roles("seller", "admin")
def product_edit(pid=None):
    item = (
        query("SELECT * FROM products WHERE id=%s AND active=TRUE", (pid,), one=True)
        if pid
        else None
    )
    if pid and (
        not item or (g.user["role"] == "seller" and item["seller_id"] != g.user["id"])
    ):
        abort(404)
    if request.method == "POST":
        write_product(pid)
        return redirect(url_for(g.user["role"]))
    return render_template(
        "product_form.html",
        product=item,
        categories=query("SELECT * FROM categories"),
        sellers=query("SELECT id,name FROM users WHERE role='seller' AND active=TRUE"),
    )


@bp.post("/manage/products/<int:pid>/delete")
@roles("seller", "admin")
def product_delete(pid):
    item = query("SELECT * FROM products WHERE id=%s", (pid,), one=True)
    if not item or (g.user["role"] == "seller" and item["seller_id"] != g.user["id"]):
        abort(404)
    if request.form.get("confirm") != "yes":
        raise ValueError("Confirma la eliminación.")
    execute("UPDATE products SET active=FALSE WHERE id=%s", (pid,))
    get_db().commit()
    return redirect(url_for(g.user["role"]))

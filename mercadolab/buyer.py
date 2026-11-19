"""Borrador comprador: aceptación comercial pendiente de su responsable."""

from flask import (
    Blueprint,
    abort,
    g,
    redirect,
    render_template,
    request,
    session,
    url_for,
)
from .db import execute, insert, get_db, query
from .security import roles
from .validation import integer
from decimal import Decimal

bp = Blueprint("buyer", __name__)


def cart_items(lock=False):
    items = []
    for pid, quantity in sorted(
        session.get("cart", {}).items(), key=lambda pair: int(pair[0])
    ):
        item = query(
            "SELECT * FROM products WHERE id=%s AND active=TRUE"
            + (" FOR UPDATE" if lock else ""),
            (int(pid),),
            one=True,
        )
        if not item or item["stock"] < quantity:
            raise ValueError(
                "Un artículo del carrito ya no tiene stock suficiente. Actualiza las cantidades o retíralo."
            )
        item["quantity"] = quantity
        item["subtotal"] = item["price"] * quantity
        items.append(item)
    return items, sum((item["subtotal"] for item in items), Decimal("0.00"))


@bp.post("/cart/<int:pid>")
@roles("buyer")
def cart_update(pid):
    quantity = integer(request.form.get("quantity", ""), 0, 999)
    cart = dict(session.get("cart", {}))
    if quantity:
        item = query(
            "SELECT stock FROM products WHERE id=%s AND active=TRUE", (pid,), one=True
        )
        if not item or quantity > item["stock"]:
            raise ValueError("Stock insuficiente.")
        if len(cart) >= 100 and str(pid) not in cart:
            raise ValueError("Máximo 100 artículos diferentes.")
        cart[str(pid)] = quantity
    else:
        cart.pop(str(pid), None)
    session["cart"] = cart
    return redirect(url_for("buyer"))


@bp.get("/buyer")
@roles("buyer")
def buyer():
    try:
        items, total = cart_items()
        error = None
    except ValueError as exc:
        items, total, error = [], Decimal("0"), str(exc)
    orders = query(
        "SELECT o.*,i.id invoice_id FROM orders o JOIN invoices i ON i.order_id=o.id WHERE buyer_id=%s ORDER BY o.id DESC",
        (g.user["id"],),
    )
    return render_template(
        "buyer.html", items=items, total=total, orders=orders, error=error
    )


@bp.post("/cart/clear")
@roles("buyer")
def cart_clear():
    session.pop("cart", None)
    return redirect(url_for("buyer"))


@bp.post("/checkout")
@roles("buyer")
def checkout():
    db = get_db()
    db.rollback()
    # Psycopg starts a transaction on the first statement (autocommit=False).
    try:
        items, total = cart_items(lock=True)
        if not items:
            raise ValueError("El carrito está vacío.")
        oid = insert(
            "INSERT INTO orders(buyer_id,total) VALUES(%s,%s) RETURNING id",
            (g.user["id"], total),
        )
        for item in items:
            execute(
                "UPDATE products SET stock=stock-%s WHERE id=%s",
                (item["quantity"], item["id"]),
            )
            execute(
                "INSERT INTO order_items(order_id,product_id,name,quantity,price) VALUES(%s,%s,%s,%s,%s)",
                (oid, item["id"], item["name"], item["quantity"], item["price"]),
            )
        iid = insert(
            "INSERT INTO invoices(order_id,buyer_name,buyer_email) VALUES(%s,%s,%s) RETURNING id",
            (oid, g.user["name"], g.user["email"]),
        )
        db.commit()
    except Exception:
        db.rollback()
        raise
    session.pop("cart", None)
    return redirect(url_for("invoice", iid=iid))


@bp.get("/invoices/<int:iid>")
@roles("buyer")
def invoice(iid):
    inv = query(
        "SELECT i.*,o.total,o.created_at FROM invoices i JOIN orders o ON o.id=i.order_id WHERE i.id=%s AND o.buyer_id=%s",
        (iid, g.user["id"]),
        one=True,
    )
    if not inv:
        abort(404)
    return render_template(
        "invoice.html",
        invoice=inv,
        items=query("SELECT * FROM order_items WHERE order_id=%s", (inv["order_id"],)),
    )

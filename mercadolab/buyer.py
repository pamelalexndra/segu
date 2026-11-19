"""Borrador comprador: aceptación comercial pendiente de su responsable."""

from flask import (
    Blueprint,
    abort,
    g,
    redirect,
    render_template,
    request,
    make_response,
    send_file,
    session,
    url_for,
)
from .db import execute, insert, get_db, query
from .security import roles
from .validation import integer
from decimal import Decimal
from io import BytesIO
from xml.sax.saxutils import escape

from reportlab.lib import colors
from reportlab.lib.enums import TA_CENTER, TA_RIGHT
from reportlab.lib.pagesizes import letter
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.lib.units import mm
from reportlab.platypus import (
    Paragraph, SimpleDocTemplate, Spacer, Table, TableStyle, KeepTogether
)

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


@bp.get("/invoices/<int:iid>/download")
@roles("buyer")
def invoice_download(iid):
    inv = query(
        "SELECT i.*,o.total,o.created_at FROM invoices i JOIN orders o ON o.id=i.order_id WHERE i.id=%s AND o.buyer_id=%s",
        (iid, g.user["id"]),
        one=True,
    )
    if not inv:
        abort(404)
    items = query("SELECT * FROM order_items WHERE order_id=%s", (inv["order_id"],))

    # Genera el comprobante como PDF real, sin depender del navegador del comprador.
    pdf_buffer = BytesIO()
    doc = SimpleDocTemplate(
        pdf_buffer,
        pagesize=letter,
        rightMargin=20 * mm,
        leftMargin=20 * mm,
        topMargin=18 * mm,
        bottomMargin=18 * mm,
        title=f"Factura MercadoLab #{iid}",
        author="MercadoLab",
    )
    styles = getSampleStyleSheet()
    styles.add(ParagraphStyle(
        name="InvoiceBrand", parent=styles["Title"], fontName="Helvetica-Bold",
        fontSize=18, leading=22, textColor=colors.HexColor("#243b53"),
        alignment=TA_CENTER, spaceAfter=4,
    ))
    styles.add(ParagraphStyle(
        name="InvoiceMeta", parent=styles["Normal"], fontSize=9,
        leading=13, textColor=colors.HexColor("#52606d"),
    ))
    styles.add(ParagraphStyle(
        name="InvoiceTotal", parent=styles["Heading2"], fontSize=15,
        leading=19, alignment=TA_RIGHT, textColor=colors.HexColor("#102a43"),
        spaceBefore=14, spaceAfter=12,
    ))
    story = [
        Paragraph("MERCADOLAB", styles["InvoiceBrand"]),
        Paragraph("COMPROBANTE DE COMPRA FICTICIA", styles["InvoiceMeta"]),
        Spacer(1, 10 * mm),
        Paragraph(f"<b>Factura #{iid}</b>", styles["Heading1"]),
        Paragraph(escape(str(inv["created_at"])), styles["InvoiceMeta"]),
        Paragraph(
            f"{escape(str(inv['buyer_name']))} · {escape(str(inv['buyer_email']))}",
            styles["InvoiceMeta"],
        ),
        Spacer(1, 8 * mm),
    ]
    data = [["Artículo", "Cantidad", "Precio unitario", "Subtotal"]]
    for item in items:
        name = Paragraph(escape(str(item["name"])), styles["BodyText"])
        unit_price = Decimal(str(item["price"]))
        subtotal = unit_price * int(item["quantity"])
        data.append([
            name,
            str(item["quantity"]),
            f"${unit_price:,.2f}",
            f"${subtotal:,.2f}",
        ])
    table = Table(data, colWidths=[86 * mm, 22 * mm, 34 * mm, 34 * mm], repeatRows=1)
    table.setStyle(TableStyle([
        ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#243b53")),
        ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
        ("FONTNAME", (0, 0), (-1, 0), "Helvetica-Bold"),
        ("FONTNAME", (0, 1), (-1, -1), "Helvetica"),
        ("FONTSIZE", (0, 0), (-1, -1), 9),
        ("LEADING", (0, 0), (-1, -1), 12),
        ("ALIGN", (1, 1), (-1, -1), "RIGHT"),
        ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 9),
        ("TOPPADDING", (0, 0), (-1, -1), 9),
        ("ROWBACKGROUNDS", (0, 1), (-1, -1), [colors.white, colors.HexColor("#f0f4f8")]),
        ("LINEBELOW", (0, 0), (-1, 0), 1, colors.HexColor("#bcccdc")),
        ("BOX", (0, 0), (-1, -1), 0.5, colors.HexColor("#d9e2ec")),
    ]))
    story.extend([
        table,
        Paragraph(f"Total pagado: ${Decimal(str(inv['total'])):,.2f}", styles["InvoiceTotal"]),
        Paragraph(
            "Sin impuestos ni cargos adicionales. Documento académico, sin validez fiscal.",
            styles["InvoiceMeta"],
        ),
    ])
    doc.build(story)
    pdf_buffer.seek(0)
    return send_file(
        pdf_buffer,
        mimetype="application/pdf",
        as_attachment=True,
        download_name=f"factura-mercadolab-{iid}.pdf",
    )

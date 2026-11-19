import secrets
import re
from decimal import Decimal, InvalidOperation
from io import BytesIO
from pathlib import Path
from flask import current_app, g, request
from PIL import Image, UnidentifiedImageError
from .db import execute, insert, get_db, query
from .validation import integer, text_field


def save_image(pid):
    upload = request.files.get("image")
    if not upload or not upload.filename:
        return
    try:
        raw = upload.read(3 * 1024 * 1024 + 1)
        if len(raw) > 3 * 1024 * 1024:
            raise ValueError("Imagen demasiado grande (máximo 3 MB).")
        with Image.open(BytesIO(raw)) as source:
            if (
                source.format not in ("JPEG", "PNG", "WEBP")
                or source.width * source.height > 16000000
            ):
                raise ValueError("Usa PNG, JPEG o WEBP de hasta 16 megapíxeles.")
            source.load()
            source.thumbnail((1600, 1600))
            filename = secrets.token_hex(20) + ".png"
            Path(current_app.config["UPLOAD_FOLDER"]).mkdir(parents=True, exist_ok=True)
            source.convert("RGB").save(
                Path(current_app.config["UPLOAD_FOLDER"]) / filename, "PNG"
            )
    except (UnidentifiedImageError, OSError, Image.DecompressionBombError) as exc:
        raise ValueError("Archivo de imagen inválido.") from exc
    execute(
        "INSERT INTO product_images(product_id,filename) VALUES(%s,%s) ON CONFLICT (product_id) DO UPDATE SET filename=EXCLUDED.filename",
        (pid, filename),
    )


def write_product(pid=None):
    name, description = text_field("name", 140), text_field("description", 5000)
    try:
        raw_price = request.form.get("price", "").strip()
        if not raw_price or not re.fullmatch(r"[0-9]+(?:[.,][0-9]{1,2})?", raw_price):
            raise ValueError("Precio inválido: utiliza solo números y un punto o coma decimal.")
        price = Decimal(raw_price.replace(",", "."))
        if (
            not price.is_finite()
            or price <= 0
            or price > Decimal("99999999.99")
            or price != price.quantize(Decimal(".01"))
        ):
            raise ValueError("Precio inválido: máximo dos decimales.")
    except InvalidOperation as exc:
        raise ValueError("Precio inválido.") from exc
    stock = integer(request.form.get("stock", ""))
    category = integer(request.form.get("category_id", ""), 1)
    if not query("SELECT id FROM categories WHERE id=%s", (category,), one=True):
        raise ValueError("Categoría inválida.")
    seller_id = (
        g.user["id"]
        if g.user["role"] == "seller"
        else integer(request.form.get("seller_id", ""), 1)
    )
    if not query(
        "SELECT id FROM users WHERE id=%s AND role='seller' AND active=TRUE",
        (seller_id,),
        one=True,
    ):
        raise ValueError("Vendedor inválido.")
    values = (seller_id, category, name, description, price, stock)
    if pid:
        execute(
            "UPDATE products SET seller_id=%s,category_id=%s,name=%s,description=%s,price=%s,stock=%s WHERE id=%s",
            values + (pid,),
        )
    else:
        pid = insert(
            "INSERT INTO products(seller_id,category_id,name,description,price,stock) VALUES(%s,%s,%s,%s,%s,%s) RETURNING id",
            values,
        )
    save_image(pid)
    get_db().commit()

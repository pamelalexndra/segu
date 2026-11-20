import unicodedata
from pathlib import Path
from flask import (
    Blueprint,
    abort,
    current_app,
    render_template,
    request,
    send_from_directory,
)
from .db import query
from .validation import integer

bp = Blueprint("catalog", __name__)


def packaged_product_directory(product_name):
    """Return the unique packaged-image directory matching a product name."""
    normalized = unicodedata.normalize("NFKD", product_name)
    slug = "".join(
        character for character in normalized if not unicodedata.combining(character)
    )
    slug = "_".join(slug.lower().replace("-", " ").split())
    image_root = Path(current_app.static_folder) / "product-images"
    matches = list(image_root.glob(f"[0-9][0-9]_{slug}"))
    return matches[0] if len(matches) == 1 else None


def packaged_product_image(product_name, position=1):
    """Return an exact packaged-image match by product name, or the generic image."""
    directory = packaged_product_directory(product_name)
    image = directory / f"imagen_{position}.jpg" if directory else None
    if not image or not image.is_file():
        return current_app.send_static_file("object.svg")
    return send_from_directory(directory, image.name, mimetype="image/jpeg")


@bp.get("/")
@bp.get("/catalog")
def index():
    search = request.args.get("q", "")[:140]
    category = request.args.get("category", "")
    sql = "SELECT p.*,c.name category FROM products p JOIN categories c ON c.id=p.category_id WHERE p.active=TRUE AND p.name ILIKE %s"
    params = ["%" + search + "%"]
    if category:
        sql += " AND category_id=%s"
        params.append(integer(category, 1))
    return render_template(
        "index.html",
        products=query(sql + " ORDER BY p.id DESC", params),
        categories=query("SELECT * FROM categories"),
        search=search,
    )


@bp.get("/products/<int:pid>")
def product(pid):
    item = query(
        "SELECT p.*,u.name seller FROM products p JOIN users u ON u.id=p.seller_id WHERE p.id=%s AND p.active=TRUE",
        (pid,),
        one=True,
    )
    if not item:
        abort(404)
    directory = packaged_product_directory(item["name"])
    gallery_positions = (
        [
            position
            for position in (1, 2, 3)
            if position == 1 or (directory / f"imagen_{position}.jpg").is_file()
        ]
        if directory
        else [1]
    )
    return render_template(
        "product.html", product=item, gallery_positions=gallery_positions
    )


@bp.get("/images/<int:pid>")
def product_image(pid):
    item = query(
        "SELECT filename FROM product_images WHERE product_id=%s", (pid,), one=True
    )
    if item:
        return send_from_directory(
            current_app.config["UPLOAD_FOLDER"], item["filename"], mimetype="image/png"
        )
    product = query(
        "SELECT name FROM products WHERE id=%s AND active=TRUE", (pid,), one=True
    )
    return (
        packaged_product_image(product["name"])
        if product
        else current_app.send_static_file("object.svg")
    )


@bp.get("/images/<int:pid>/<int:position>")
def product_gallery_image(pid, position):
    if position not in (1, 2, 3):
        abort(404)
    if position == 1:
        return product_image(pid)
    product = query(
        "SELECT name FROM products WHERE id=%s AND active=TRUE", (pid,), one=True
    )
    return (
        packaged_product_image(product["name"], position)
        if product
        else current_app.send_static_file("object.svg")
    )

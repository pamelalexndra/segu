from flask import Blueprint, abort, current_app, render_template, request, send_from_directory
from .db import query
from .validation import integer

bp = Blueprint('catalog', __name__)


@bp.get('/')
@bp.get('/catalog')
def index():
    search = request.args.get('q', '')[:140]
    category = request.args.get('category', '')
    sql = 'SELECT p.*,c.name category FROM products p JOIN categories c ON c.id=p.category_id WHERE p.active=TRUE AND p.name ILIKE %s'
    params = ['%' + search + '%']
    if category:
        sql += ' AND category_id=%s'
        params.append(integer(category, 1))
    return render_template('index.html', products=query(sql + ' ORDER BY p.id DESC', params),
                           categories=query('SELECT * FROM categories'), search=search)



@bp.get('/products/<int:pid>')
def product(pid):
    item = query('SELECT p.*,u.name seller FROM products p JOIN users u ON u.id=p.seller_id WHERE p.id=%s AND p.active=TRUE', (pid,), one=True)
    if not item:
        abort(404)
    return render_template('product.html', product=item)



@bp.get('/images/<int:pid>')
def product_image(pid):
    item = query('SELECT filename FROM product_images WHERE product_id=%s', (pid,), one=True)
    if not item:
        return current_app.send_static_file('object.svg')
    return send_from_directory(current_app.config['UPLOAD_FOLDER'], item['filename'], mimetype='image/png')


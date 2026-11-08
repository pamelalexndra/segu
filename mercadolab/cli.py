import os
import click
import psycopg
from flask.cli import with_appcontext
from werkzeug.security import generate_password_hash
from .db import execute, get_db, insert, query

# Relaciones por clave natural (nombre de categoría, correo); los ids reales los decide PostgreSQL.
DEMO_CATEGORIES = ('Objetos de colección', 'Arte y diseño', 'Sets y ediciones especiales')
DEMO_USERS = (
    ('buyer', 'Ana Coleccionista', 'buyer@demo.invalid'),
    ('seller', 'Estudio Norte', 'seller@demo.invalid'),
    ('admin', 'Administración', 'admin@demo.invalid'),
)
DEMO_DESCRIPTION = 'Una pieza singular seleccionada para tu colección. Datos e imagen ilustrativos.'
DEMO_STOCK = 8
# (correo del vendedor, nombre de categoría, producto, precio)
DEMO_PRODUCTS = (
    ('seller@demo.invalid', 'Objetos de colección', 'Cámara de colección', '145.00'),
    ('seller@demo.invalid', 'Arte y diseño', 'Miniatura de dinosaurio', '68.00'),
    ('seller@demo.invalid', 'Sets y ediciones especiales', 'Edición de archivo', '39.50'),
    ('seller@demo.invalid', 'Objetos de colección', 'Vehículo a escala', '92.00'),
)
# Serializa ejecuciones concurrentes de seed dentro de la transacción; se libera al commit/rollback.
SEED_LOCK_KEY = 4_826_101


def ensure_category(name):
    row = query('SELECT id FROM categories WHERE name=%s', (name,), one=True)
    if row:
        return row['id'], False
    # categories.id no es identidad en el esquema vigente: siguiente id libre, protegido por SEED_LOCK_KEY.
    return insert('INSERT INTO categories(id,name) SELECT COALESCE(MAX(id),0)+1, %s FROM categories RETURNING id', (name,)), True


def ensure_user(role, name, email, password):
    row = query('SELECT id, role, active FROM users WHERE email=%s', (email,), one=True)
    if row:
        if row['role'] != role or not row['active']:
            raise click.ClickException(f'La cuenta existente {email} no es un {role} activo; no se modifica.')
        return row['id'], False
    return insert('INSERT INTO users(name,email,password_hash,role) VALUES(%s,%s,%s,%s) RETURNING id',
                  (name, email, generate_password_hash(password), role)), True


def ensure_product(seller_id, category_id, name, price):
    row = query('SELECT id FROM products WHERE seller_id=%s AND name=%s', (seller_id, name), one=True)
    if row:
        return row['id'], False
    return insert('INSERT INTO products(seller_id,category_id,name,description,price,stock) VALUES(%s,%s,%s,%s,%s,%s) RETURNING id',
                  (seller_id, category_id, name, DEMO_DESCRIPTION, price, DEMO_STOCK)), True


def seed_demo_data(password, categories, users, products):
    """Crea solo lo que falta y devuelve el número de filas nuevas. No hace commit."""
    execute('SELECT pg_advisory_xact_lock(%s)', (SEED_LOCK_KEY,))
    created = dict(categories=0, users=0, products=0)
    category_ids, user_ids = {}, {}
    for name in categories:
        category_ids[name], new = ensure_category(name)
        created['categories'] += new
    for role, name, email in users:
        user_ids[email], new = ensure_user(role, name, email, password)
        created['users'] += new
    for seller_email, category, name, price in products:
        _, new = ensure_product(user_ids[seller_email], category_ids[category], name, price)
        created['products'] += new
    return created


@click.command('seed')
@with_appcontext
def seed():
    """Crea datos ficticios; exige contraseña demo explícita."""
    password = os.environ.get('DEMO_PASSWORD', '')
    if len(password) < 12:
        raise click.ClickException('Configura DEMO_PASSWORD (12 caracteres mínimo).')
    db = get_db()
    try:
        created = seed_demo_data(password, DEMO_CATEGORIES, DEMO_USERS, DEMO_PRODUCTS)
        db.commit()
    except psycopg.Error as error:
        db.rollback()
        raise click.ClickException(f'Semillas revertidas, no se guardó ningún cambio: {type(error).__name__}: {error}') from error
    except BaseException:
        db.rollback()
        raise
    click.echo('Semillas ficticias disponibles. Nuevas filas: {categories} categorías, {users} usuarios, {products} productos.'.format(**created))

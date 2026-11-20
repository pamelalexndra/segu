import os
import click
import psycopg
from flask.cli import with_appcontext
from werkzeug.security import generate_password_hash
from .db import execute, get_db, insert, query

# Relaciones por clave natural (nombre de categoría, correo); los ids reales los decide PostgreSQL.
DEMO_CATEGORIES = (
    "Objetos de colección",
    "Arte y diseño",
    "Sets y ediciones especiales",
)
DEMO_USERS = (
    ("buyer", "Ana Coleccionista", "buyer@demo.invalid"),
    ("seller", "Estudio Norte", "seller@demo.invalid"),
    ("admin", "Administración", "admin@demo.invalid"),
)
# (correo del vendedor, categoría, producto, descripción, precio, existencias)
DEMO_PRODUCTS = (
    (
        "seller@demo.invalid",
        "Objetos de colección",
        "Cámara de colección",
        "Una pieza singular seleccionada para tu colección. Datos e imagen ilustrativos.",
        "145.00",
        8,
    ),
    (
        "seller@demo.invalid",
        "Arte y diseño",
        "Miniatura de dinosaurio",
        "Una pieza singular seleccionada para tu colección. Datos e imagen ilustrativos.",
        "68.00",
        8,
    ),
    (
        "seller@demo.invalid",
        "Sets y ediciones especiales",
        "Edición de archivo",
        "Una pieza singular seleccionada para tu colección. Datos e imagen ilustrativos.",
        "39.50",
        8,
    ),
    (
        "seller@demo.invalid",
        "Objetos de colección",
        "Vehículo a escala",
        "Una pieza singular seleccionada para tu colección. Datos e imagen ilustrativos.",
        "92.00",
        8,
    ),
    (
        "seller@demo.invalid",
        "Objetos de colección",
        "Oso de peluche clásico",
        "Oso suave de felpa, ideal para abrazar y regalar.",
        "14.99",
        25,
    ),
    (
        "seller@demo.invalid",
        "Objetos de colección",
        "Bloques de construcción 120 piezas",
        "Set de bloques coloridos para construir figuras y estructuras.",
        "24.50",
        42,
    ),
    (
        "seller@demo.invalid",
        "Objetos de colección",
        "Carro deportivo a escala",
        "Automóvil de juguete con ruedas libres y diseño deportivo.",
        "9.99",
        0,
    ),
    (
        "seller@demo.invalid",
        "Objetos de colección",
        "Muñeca con vestido rosa",
        "Muñeca articulada con vestido y accesorios para juego imaginativo.",
        "19.75",
        18,
    ),
    (
        "seller@demo.invalid",
        "Objetos de colección",
        "Rompecabezas de animales",
        "Rompecabezas ilustrado para estimular atención y coordinación.",
        "11.50",
        37,
    ),
    (
        "seller@demo.invalid",
        "Objetos de colección",
        "Robot articulado",
        "Robot de juguete con extremidades móviles y acabado futurista.",
        "29.99",
        12,
    ),
    (
        "seller@demo.invalid",
        "Objetos de colección",
        "Pelota de fútbol infantil",
        "Pelota ligera para juegos recreativos al aire libre.",
        "12.00",
        50,
    ),
    (
        "seller@demo.invalid",
        "Objetos de colección",
        "Tren de madera",
        "Tren de madera con vagones acoplables y bordes redondeados.",
        "22.90",
        7,
    ),
    (
        "seller@demo.invalid",
        "Objetos de colección",
        "Dinosaurio T-Rex de juguete",
        "Figura de dinosaurio con textura y detalles realistas.",
        "16.99",
        33,
    ),
    (
        "seller@demo.invalid",
        "Objetos de colección",
        "Juego de cocina infantil",
        "Set con utensilios y alimentos de juguete para representar recetas.",
        "34.50",
        5,
    ),
    (
        "seller@demo.invalid",
        "Objetos de colección",
        "Avión de juguete",
        "Avión resistente y ligero para imaginar aventuras aéreas.",
        "13.25",
        21,
    ),
    (
        "seller@demo.invalid",
        "Objetos de colección",
        "Pista de carreras",
        "Circuito ensamblable con curvas y accesorios de carreras.",
        "39.99",
        9,
    ),
    (
        "seller@demo.invalid",
        "Objetos de colección",
        "Camión de bomberos",
        "Vehículo de rescate con escalera móvil y ruedas giratorias.",
        "18.50",
        46,
    ),
    (
        "seller@demo.invalid",
        "Objetos de colección",
        "Set de plastilina",
        "Masas de colores para crear formas y personajes.",
        "8.75",
        31,
    ),
    (
        "seller@demo.invalid",
        "Objetos de colección",
        "Casita de muñecas",
        "Casa en miniatura con varias habitaciones para juego creativo.",
        "49.99",
        3,
    ),
    (
        "seller@demo.invalid",
        "Objetos de colección",
        "Juego de memoria",
        "Tarjetas ilustradas para practicar memoria y concentración.",
        "7.99",
        40,
    ),
    (
        "seller@demo.invalid",
        "Objetos de colección",
        "Ajedrez infantil",
        "Juego de estrategia con tablero y piezas de fácil manejo.",
        "15.00",
        14,
    ),
    (
        "seller@demo.invalid",
        "Objetos de colección",
        "Camión volquete",
        "Camión de construcción con tolva basculante funcional.",
        "17.90",
        0,
    ),
    (
        "seller@demo.invalid",
        "Objetos de colección",
        "Helicóptero de juguete",
        "Helicóptero con hélices giratorias y diseño de rescate.",
        "14.50",
        26,
    ),
    (
        "seller@demo.invalid",
        "Objetos de colección",
        "Kit de doctor",
        "Maletín con instrumentos médicos de juguete para juego de roles.",
        "21.99",
        17,
    ),
    (
        "seller@demo.invalid",
        "Objetos de colección",
        "Peluche de conejo",
        "Conejo de felpa con orejas largas y acabado suave.",
        "13.99",
        44,
    ),
    (
        "seller@demo.invalid",
        "Objetos de colección",
        "Patineta de dedos",
        "Mini patineta para practicar trucos con los dedos.",
        "6.50",
        28,
    ),
    (
        "seller@demo.invalid",
        "Objetos de colección",
        "Juego de bolos infantil",
        "Set de pinos y pelota liviana para jugar en interiores.",
        "19.99",
        6,
    ),
    (
        "seller@demo.invalid",
        "Objetos de colección",
        "Barco de juguete",
        "Barquito de plástico para juegos de imaginación y agua.",
        "10.99",
        35,
    ),
    (
        "seller@demo.invalid",
        "Objetos de colección",
        "Cubo Rubik 3x3",
        "Cubo de colores para practicar lógica y resolución de problemas.",
        "8.99",
        49,
    ),
    (
        "seller@demo.invalid",
        "Objetos de colección",
        "Set de animales de granja",
        "Colección de figuras de animales para crear una granja.",
        "23.75",
        15,
    ),
    (
        "seller@demo.invalid",
        "Objetos de colección",
        "Camioneta todoterreno",
        "Vehículo de juguete robusto con ruedas grandes.",
        "20.00",
        11,
    ),
    (
        "seller@demo.invalid",
        "Objetos de colección",
        "Guitarra infantil",
        "Guitarra de juguete para explorar ritmos y sonidos.",
        "27.50",
        4,
    ),
    (
        "seller@demo.invalid",
        "Objetos de colección",
        "Kit de burbujas",
        "Juego de pompas de jabón para actividades al aire libre.",
        "5.99",
        38,
    ),
    (
        "seller@demo.invalid",
        "Objetos de colección",
        "Balón de baloncesto mini",
        "Balón pequeño de goma para practicar lanzamientos.",
        "11.99",
        22,
    ),
    (
        "seller@demo.invalid",
        "Objetos de colección",
        "Títeres de animales",
        "Títeres de mano para contar historias y dramatizar.",
        "18.99",
        8,
    ),
    (
        "seller@demo.invalid",
        "Objetos de colección",
        "Laberinto de madera",
        "Juego de destreza para guiar una bola por un recorrido.",
        "25.99",
        19,
    ),
    (
        "seller@demo.invalid",
        "Objetos de colección",
        "Set de herramientas infantil",
        "Caja con martillo, llave y herramientas de juguete.",
        "32.00",
        2,
    ),
    (
        "seller@demo.invalid",
        "Objetos de colección",
        "Cometa arcoíris",
        "Cometa ligera y colorida para volar al aire libre.",
        "14.25",
        30,
    ),
    (
        "seller@demo.invalid",
        "Objetos de colección",
        "Juego de pesca magnética",
        "Cañas y peces magnéticos para coordinación mano-ojo.",
        "16.50",
        0,
    ),
    (
        "seller@demo.invalid",
        "Objetos de colección",
        "Cohete espacial de juguete",
        "Nave espacial de juguete para imaginar misiones al espacio.",
        "28.99",
        24,
    ),
)
# Serializa ejecuciones concurrentes de seed dentro de la transacción; se libera al commit/rollback.
SEED_LOCK_KEY = 4_826_101


def ensure_category(name):
    row = query("SELECT id FROM categories WHERE name=%s", (name,), one=True)
    if row:
        return row["id"], False
    # categories.id no es identidad en el esquema vigente: siguiente id libre, protegido por SEED_LOCK_KEY.
    return (
        insert(
            "INSERT INTO categories(id,name) SELECT COALESCE(MAX(id),0)+1, %s FROM categories RETURNING id",
            (name,),
        ),
        True,
    )


def ensure_user(role, name, email, password):
    row = query("SELECT id, role, active FROM users WHERE email=%s", (email,), one=True)
    if row:
        if row["role"] != role or not row["active"]:
            raise click.ClickException(
                f"La cuenta existente {email} no es un {role} activo; no se modifica."
            )
        return row["id"], False
    return (
        insert(
            "INSERT INTO users(name,email,password_hash,role) VALUES(%s,%s,%s,%s) RETURNING id",
            (name, email, generate_password_hash(password), role),
        ),
        True,
    )


def ensure_product(seller_id, category_id, name, description, price, stock):
    row = query(
        "SELECT id FROM products WHERE seller_id=%s AND name=%s",
        (seller_id, name),
        one=True,
    )
    if row:
        return row["id"], False
    return (
        insert(
            "INSERT INTO products(seller_id,category_id,name,description,price,stock) VALUES(%s,%s,%s,%s,%s,%s) RETURNING id",
            (seller_id, category_id, name, description, price, stock),
        ),
        True,
    )


def seed_demo_data(password, categories, users, products):
    """Crea solo lo que falta y devuelve el número de filas nuevas. No hace commit."""
    execute("SELECT pg_advisory_xact_lock(%s)", (SEED_LOCK_KEY,))
    created = dict(categories=0, users=0, products=0)
    category_ids, user_ids = {}, {}
    for name in categories:
        category_ids[name], new = ensure_category(name)
        created["categories"] += new
    for role, name, email in users:
        user_ids[email], new = ensure_user(role, name, email, password)
        created["users"] += new
    for seller_email, category, name, description, price, stock in products:
        _, new = ensure_product(
            user_ids[seller_email],
            category_ids[category],
            name,
            description,
            price,
            stock,
        )
        created["products"] += new
    return created


@click.command("seed")
@with_appcontext
def seed():
    """Crea datos ficticios; exige contraseña demo explícita."""
    password = os.environ.get("DEMO_PASSWORD", "")
    if len(password) < 12:
        raise click.ClickException("Configura DEMO_PASSWORD (12 caracteres mínimo).")
    db = get_db()
    try:
        created = seed_demo_data(password, DEMO_CATEGORIES, DEMO_USERS, DEMO_PRODUCTS)
        db.commit()
    except psycopg.Error as error:
        db.rollback()
        raise click.ClickException(
            f"Semillas revertidas, no se guardó ningún cambio: {type(error).__name__}: {error}"
        ) from error
    except BaseException:
        db.rollback()
        raise
    click.echo(
        "Semillas ficticias disponibles. Nuevas filas: {categories} categorías, {users} usuarios, {products} productos.".format(
            **created
        )
    )

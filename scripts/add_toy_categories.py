"""Añade las tres categorías aprobadas usando la conexión configurada de Flask.

Ejecutar desde la raíz: python -m scripts.add_toy_categories
"""

from mercadolab import create_app
from mercadolab.cli import SEED_LOCK_KEY, ensure_category
from mercadolab.db import get_db

CATEGORIES = ("Figuras de acción", "Peluches", "Vehículos a escala")


def add_categories():
    connection = get_db()
    try:
        connection.execute("SELECT pg_advisory_xact_lock(%s)", (SEED_LOCK_KEY,))
        created = sum(ensure_category(name)[1] for name in CATEGORIES)
        connection.commit()
    except BaseException:
        connection.rollback()
        raise
    return created


def main():
    with create_app().app_context():
        created = add_categories()
    print(f"Categorias nuevas: {created}. Disponibles: " + ", ".join(CATEGORIES))


if __name__ == "__main__":
    main()

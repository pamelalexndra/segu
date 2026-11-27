"""Solo PostgreSQL local ficticio; esquema/seed importados previamente."""

import os
import uuid
import pytest
from werkzeug.security import generate_password_hash
from mercadolab import cli, create_app
from mercadolab.db import execute, insert, query, get_db

pytestmark = pytest.mark.skipif(
    os.environ.get("RUN_DB_TESTS") != "1",
    reason="Requiere PostgreSQL de pruebas explícita",
)


@pytest.fixture
def db_app():
    if not os.environ.get("PGDATABASE", "").startswith("mercadolab_test"):
        pytest.fail(
            "PGDATABASE debe empezar con mercadolab_test; nunca usar datos personales."
        )
    if os.environ.get("PGHOST", "127.0.0.1") not in ("127.0.0.1", "localhost", "::1"):
        pytest.fail("Las pruebas solo se conectan a PostgreSQL local.")
    app = create_app({"TESTING": True, "SECRET_KEY": "integration-secret-" * 3})
    yield app


def isolated_seed_data(suffix):
    """Nombres únicos: no depende de que la base esté vacía ni de ids que empiecen en 1."""
    categories = (f"Seed A {suffix}", f"Seed B {suffix}")
    email = f"seed-seller-{suffix}@demo.invalid"
    users = (("seller", "Seed fixture", email),)
    products = (
        (
            email,
            categories[1],
            f"Seed producto 1 {suffix}",
            "Descripción 1",
            "10.00",
            8,
        ),
        (
            email,
            categories[0],
            f"Seed producto 2 {suffix}",
            "Descripción 2",
            "12.50",
            0,
        ),
    )
    return categories, users, products


def test_seed_command_creates_demo_data_and_is_idempotent(db_app, monkeypatch):
    """Ejecuta el comando real dos veces; deja solo las semillas ficticias documentadas en mercadolab_test."""
    monkeypatch.setenv("DEMO_PASSWORD", "fixture-password-123")
    runner = db_app.test_cli_runner()
    for _ in range(2):
        result = runner.invoke(args=["seed"])
        assert result.exit_code == 0, result.output
    assert "Nuevas filas: 0 categorías, 0 usuarios, 0 productos" in result.output
    with db_app.app_context():
        for name in cli.DEMO_CATEGORIES:
            assert (
                query(
                    "SELECT COUNT(*) n FROM categories WHERE name=%s", (name,), one=True
                )["n"]
                == 1
            )
        for role, _, email in cli.DEMO_USERS:
            assert (
                query("SELECT role FROM users WHERE email=%s", (email,))[0]["role"]
                == role
            )
        for email, category, name, _, _, _ in cli.DEMO_PRODUCTS:
            rows = query(
                "SELECT c.name category FROM products p JOIN users u ON u.id=p.seller_id "
                "JOIN categories c ON c.id=p.category_id WHERE u.email=%s AND p.name=%s",
                (email, name),
            )
            assert [r["category"] for r in rows] == [category]
        get_db().rollback()


def test_seed_resolves_real_ids_not_starting_at_one(db_app):
    suffix = uuid.uuid4().hex
    categories, users, products = isolated_seed_data(suffix)
    with db_app.app_context():
        try:
            # Categoría previa con id alto y otra ocupando el siguiente id: el seed debe usar ids reales.
            high = query("SELECT COALESCE(MAX(id),0)+1000 n FROM categories", one=True)[
                "n"
            ]
            assert (
                insert(
                    "INSERT INTO categories(id,name) VALUES(%s,%s) RETURNING id",
                    (high, categories[1]),
                )
                == high
            )
            created = cli.seed_demo_data(
                "fixture-password-123", categories, users, products
            )
            assert created == dict(categories=1, users=1, products=2)
            ids = {
                r["name"]: r["id"]
                for r in query(
                    "SELECT id,name FROM categories WHERE name = ANY(%s)",
                    (list(categories),),
                )
            }
            assert ids[categories[1]] == high and ids[categories[0]] == high + 1
            seller = query(
                "SELECT id FROM users WHERE email=%s", (users[0][2],), one=True
            )["id"]
            for _, category, name, _, _, _ in products:
                row = query(
                    "SELECT seller_id, category_id FROM products WHERE name=%s",
                    (name,),
                    one=True,
                )
                assert row == dict(seller_id=seller, category_id=ids[category])
            assert cli.seed_demo_data(
                "fixture-password-123", categories, users, products
            ) == dict(categories=0, users=0, products=0)
            assert (
                query(
                    "SELECT COUNT(*) n FROM products WHERE seller_id=%s",
                    (seller,),
                    one=True,
                )["n"]
                == 2
            )
        finally:
            get_db().rollback()
        assert (
            query("SELECT id FROM categories WHERE name = ANY(%s)", (list(categories),))
            == []
        )


def test_seed_command_failure_leaves_no_partial_data(db_app, monkeypatch):
    suffix = uuid.uuid4().hex
    categories, users, products = isolated_seed_data(suffix)
    broken = products + (
        (users[0][2], categories[0], f"Seed inválido {suffix}", "Inválido", "0.00", 1),
    )  # viola CHECK(price>0)
    monkeypatch.setattr(cli, "DEMO_CATEGORIES", categories)
    monkeypatch.setattr(cli, "DEMO_USERS", users)
    monkeypatch.setattr(cli, "DEMO_PRODUCTS", broken)
    monkeypatch.setenv("DEMO_PASSWORD", "fixture-password-123")
    try:
        result = db_app.test_cli_runner().invoke(args=["seed"])
        assert result.exit_code != 0 and "CheckViolation" in result.output
        with db_app.app_context():
            assert (
                query(
                    "SELECT id FROM categories WHERE name = ANY(%s)",
                    (list(categories),),
                )
                == []
            )
            assert query("SELECT id FROM users WHERE email=%s", (users[0][2],)) == []
            assert (
                query("SELECT id FROM products WHERE name LIKE %s", (f"%{suffix}",))
                == []
            )
            get_db().rollback()
    finally:
        # Solo si una regresión hubiera confirmado datos parciales: filas con el sufijo único de esta prueba.
        with db_app.app_context():
            execute("DELETE FROM products WHERE name LIKE %s", (f"%{suffix}",))
            execute("DELETE FROM users WHERE email=%s", (users[0][2],))
            execute("DELETE FROM categories WHERE name = ANY(%s)", (list(categories),))
            get_db().commit()


def test_postgresql_schema_and_seed(db_app):
    with db_app.app_context():
        for table in (
            "users",
            "categories",
            "products",
            "orders",
            "order_items",
            "invoices",
            "product_images",
            "collections",
            "warranty_documents",
        ):
            assert query(
                "SELECT table_name FROM information_schema.tables WHERE table_schema=current_schema() AND table_name=%s",
                (table,),
            )
        assert query("SELECT COUNT(*) n FROM categories", one=True)["n"] >= 3
        assert {u["role"] for u in query("SELECT DISTINCT role FROM users")} == {
            "buyer",
            "seller",
            "admin",
        }
        get_db().rollback()


def test_real_registration_and_role_boundaries(db_app):
    """Only touches newly generated fixture accounts; no destructive reset."""
    suffix = uuid.uuid4().hex
    emails = [f"{role}-{suffix}@demo.invalid" for role in ("buyer", "seller", "admin")]
    password = "Fixture-password-123!"
    try:
        client = db_app.test_client()
        client.get("/register")
        with client.session_transaction() as state:
            token = state["csrf"]
        response = client.post(
            "/register",
            data=dict(
                csrf=token,
                name="Fixture buyer",
                email=emails[0],
                password=password,
                confirm_password=password,
                role="admin",
            ),
        )
        assert response.status_code == 302
        with db_app.app_context():
            buyer = query("SELECT * FROM users WHERE email=%s", (emails[0],), one=True)
            assert buyer["role"] == "buyer"
            assert buyer["password_hash"] != password
            for role, email in zip(("seller", "admin"), emails[1:]):
                generated = insert(
                    "INSERT INTO users(name,email,role,password_hash) VALUES(%s,%s,%s,%s) RETURNING id",
                    ("Fixture", email, role, generate_password_hash(password)),
                )
                assert generated > 0
            get_db().commit()
        for email, allowed, denied in zip(
            emails, ("/buyer", "/seller", "/admin"), ("/admin", "/admin", "/seller")
        ):
            client = db_app.test_client()
            client.get("/login")
            with client.session_transaction() as state:
                token = state["csrf"]
            assert (
                client.post(
                    "/login", data=dict(csrf=token, email=email, password="wrong")
                ).status_code
                == 401
            )
            assert (
                client.post(
                    "/login", data=dict(csrf=token, email=email, password=password)
                ).status_code
                == 302
            )
            assert client.get(allowed).status_code == 200
            assert client.get(denied).status_code == 403
    finally:
        with db_app.app_context():
            for email in emails:
                execute("DELETE FROM users WHERE email=%s", (email,))
            get_db().commit()


def test_real_insert_rollback(db_app):
    email = f"rollback-{uuid.uuid4().hex}@demo.invalid"
    with db_app.app_context():
        uid = insert(
            "INSERT INTO users(name,email,password_hash) VALUES(%s,%s,%s) RETURNING id",
            ("Rollback fixture", email, generate_password_hash("fixture-password-123")),
        )
        assert uid > 0
        assert (
            query("SELECT active FROM users WHERE id=%s", (uid,), one=True)["active"]
            is True
        )
        get_db().rollback()
        assert query("SELECT id FROM users WHERE email=%s", (email,), one=True) is None

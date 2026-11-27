"""Regresión de `flask seed` (ForeignKeyViolation category_id=1). Dobles en memoria: no validan SQL real."""

import psycopg
import pytest
from mercadolab import cli, create_app


class FakeTables:
    """Simula solo las sentencias de cli.py; ids iniciales deliberadamente lejos de 1."""

    def __init__(
        self, categories=None, users=None, next_user_id=500, next_product_id=900
    ):
        self.categories = dict(categories or {})
        self.users = dict(users or {})
        self.products = {}
        self.next_user_id, self.next_product_id = next_user_id, next_product_id
        self.locks = 0

    def query(self, sql, args=(), one=False):
        if sql.startswith("SELECT id FROM categories WHERE name"):
            found = [
                dict(id=i) for i, name in self.categories.items() if name == args[0]
            ]
        elif sql.startswith("SELECT id, role, active FROM users WHERE email"):
            found = [
                dict(id=i, role=u["role"], active=u["active"])
                for i, u in self.users.items()
                if u["email"] == args[0]
            ]
        elif sql.startswith("SELECT id FROM products WHERE seller_id"):
            found = [
                dict(id=i)
                for i, p in self.products.items()
                if (p["seller_id"], p["name"]) == tuple(args)
            ]
        else:
            raise AssertionError(sql)
        return (found[0] if found else None) if one else found

    def insert(self, sql, args=()):
        if "INTO categories" in sql:
            new_id = max(self.categories, default=0) + 1
            self.categories[new_id] = args[0]
        elif "INTO users" in sql:
            new_id, self.next_user_id = self.next_user_id, self.next_user_id + 1
            self.users[new_id] = dict(
                name=args[0], email=args[1], role=args[3], active=True
            )
        elif "INTO products" in sql:
            seller_id, category_id = args[0], args[1]
            if category_id not in self.categories:
                raise psycopg.errors.ForeignKeyViolation("products_category_id_fkey")
            if seller_id not in self.users:
                raise psycopg.errors.ForeignKeyViolation("products_seller_id_fkey")
            new_id, self.next_product_id = (
                self.next_product_id,
                self.next_product_id + 1,
            )
            self.products[new_id] = dict(
                seller_id=seller_id,
                category_id=category_id,
                name=args[2],
                description=args[3],
                price=args[4],
                stock=args[5],
            )
        else:
            raise AssertionError(sql)
        return new_id

    def execute(self, sql, args=()):
        assert "pg_advisory_xact_lock" in sql
        self.locks += 1
        return 1


@pytest.fixture
def tables(monkeypatch):
    # Trampa: id 1 ocupado por otra categoría; la demo existente vive en id 41.
    fake = FakeTables(categories={1: "Categoría ajena", 41: "Arte y diseño"})
    for name in ("query", "insert", "execute"):
        monkeypatch.setattr(cli, name, getattr(fake, name))
    return fake


def seed(password="demo-password-123"):
    return cli.seed_demo_data(
        password, cli.DEMO_CATEGORIES, cli.DEMO_USERS, cli.DEMO_PRODUCTS
    )


def test_demo_products_reference_categories_and_sellers_by_key_not_id():
    emails = {email for role, _, email in cli.DEMO_USERS if role == "seller"}
    for seller_email, category, name, description, price, stock in cli.DEMO_PRODUCTS:
        assert isinstance(category, str) and category in cli.DEMO_CATEGORIES
        assert seller_email in emails
        assert "?" not in name
        assert description and len(description) <= 5000
        assert float(price) > 0 and 0 <= stock <= 100000


def test_seed_uses_real_ids_when_they_do_not_start_at_one(tables):
    created = seed()
    assert created == dict(categories=2, users=3, products=40)
    assert tables.locks == 1
    ids = {name: i for i, name in tables.categories.items()}
    assert ids["Arte y diseño"] == 41
    assert (
        ids["Objetos de colección"] == 42 and ids["Sets y ediciones especiales"] == 43
    )
    seller_id = next(
        i for i, u in tables.users.items() if u["email"] == "seller@demo.invalid"
    )
    assert seller_id >= 500
    by_name = {p["name"]: p for p in tables.products.values()}
    for _, category, name, _, _, _ in cli.DEMO_PRODUCTS:
        assert by_name[name]["category_id"] == ids[category]
        assert by_name[name]["seller_id"] == seller_id
    assert all(p["category_id"] != 1 for p in tables.products.values())


def test_seed_twice_creates_nothing_new(tables):
    seed()
    snapshot = (dict(tables.categories), dict(tables.users), dict(tables.products))
    assert seed() == dict(categories=0, users=0, products=0)
    assert (tables.categories, tables.users, tables.products) == snapshot


def test_seed_does_not_reuse_demo_email_with_other_role(tables):
    tables.users[7] = dict(
        name="Otra", email="seller@demo.invalid", role="buyer", active=True
    )
    with pytest.raises(cli.click.ClickException, match="seller@demo.invalid"):
        seed()
    assert tables.products == {}


class RecordingConnection:
    def __init__(self):
        self.calls = []

    def commit(self):
        self.calls.append("commit")

    def rollback(self):
        self.calls.append("rollback")


@pytest.fixture
def seed_runner(monkeypatch):
    connection = RecordingConnection()
    monkeypatch.setattr(cli, "get_db", lambda: connection)
    monkeypatch.setenv("DEMO_PASSWORD", "demo-password-123")
    app = create_app({"TESTING": True, "SECRET_KEY": "test-secret-" * 4})
    return app.test_cli_runner(), connection


def test_seed_command_commits_once_on_success(tables, seed_runner):
    runner, connection = seed_runner
    result = runner.invoke(args=["seed"])
    assert result.exit_code == 0, result.output
    assert connection.calls == ["commit"]
    assert "2 categorías, 3 usuarios, 40 productos" in result.output


def test_seed_command_rolls_back_everything_on_database_error(
    tables, seed_runner, monkeypatch
):
    runner, connection = seed_runner
    monkeypatch.setattr(
        cli, "ensure_category", lambda name: (1234, True)
    )  # id inexistente, como el fallo original
    result = runner.invoke(args=["seed"])
    assert result.exit_code != 0
    assert connection.calls == ["rollback"]
    assert "ForeignKeyViolation" in result.output and "revertidas" in result.output


def test_seed_command_requires_demo_password_before_connecting(
    seed_runner, monkeypatch
):
    runner, connection = seed_runner
    monkeypatch.setenv("DEMO_PASSWORD", "short")
    monkeypatch.setattr(
        cli, "seed_demo_data", lambda *args: pytest.fail("no debe tocar la base")
    )
    result = runner.invoke(args=["seed"])
    assert result.exit_code != 0 and "DEMO_PASSWORD" in result.output
    assert connection.calls == []

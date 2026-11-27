import pytest
import psycopg
from flask import url_for
from mercadolab import create_app
from mercadolab import db


def test_factory_and_blueprints_do_not_connect(monkeypatch):
    def forbidden(*args, **kwargs):
        pytest.fail("La factoría no debe conectarse a PostgreSQL")

    monkeypatch.setattr(db.psycopg, "connect", forbidden)
    app = create_app({"TESTING": True, "SECRET_KEY": "factory-test-secret-" * 3})
    assert set(app.blueprints) == {"auth", "catalog", "buyer", "seller", "admin"}
    with app.test_request_context():
        for old, new, values in [
            ("login", "auth.login", {}),
            ("register", "auth.register", {}),
            ("index", "catalog.index", {}),
            ("product", "catalog.product", {"pid": 2}),
            ("buyer", "buyer.buyer", {}),
            ("seller", "seller.seller", {}),
            ("admin", "admin.admin", {}),
            ("invoice", "buyer.invoice", {"iid": 3}),
            ("product_edit", "seller.product_edit", {"pid": 2}),
            ("user_edit", "admin.user_edit", {"uid": 1}),
        ]:
            assert url_for(old, **values) == url_for(new, **values)


def test_write_helpers_separate_generated_id_from_affected_rows(monkeypatch):
    class Cursor:
        rowcount = 1

        def __enter__(self):
            return self

        def __exit__(self, *args):
            pass

        def execute(self, sql, args):
            self.sql, self.args = sql, args

        def fetchone(self):
            return {"id": 42}

    cursor = Cursor()

    class Connection:
        def cursor(self):
            return cursor

    monkeypatch.setattr(db, "get_db", lambda: Connection())
    assert (
        db.insert("INSERT INTO example(name) VALUES(%s) RETURNING id", ("value",)) == 42
    )
    assert cursor.args == ("value",)
    assert db.execute("UPDATE example SET name=%s", ("next",)) == 1


def test_database_connection_is_reused_and_closed(monkeypatch):
    calls = []

    class Connection:
        closed = False

        def close(self):
            self.closed = True

    connection = Connection()

    def connect(**kwargs):
        calls.append(kwargs)
        return connection

    monkeypatch.setattr(db.psycopg, "connect", connect)
    app = create_app({"TESTING": True, "SECRET_KEY": "connection-test-" * 3})
    with app.app_context():
        assert db.get_db() is db.get_db()
    assert len(calls) == 1
    assert calls[0]["autocommit"] is False
    assert connection.closed


def test_postgresql_integrity_maps_to_conflict(client, monkeypatch):
    import mercadolab.auth as auth
    from conftest import csrf

    def conflict(*args, **kwargs):
        raise psycopg.IntegrityError("synthetic conflict")

    monkeypatch.setattr(auth, "execute", conflict)
    response = client.post(
        "/register",
        data=dict(
            csrf=csrf(client),
            name="Ana",
            email="ana@demo.invalid",
            password="Password-demo-123!",
            confirm_password="Password-demo-123!",
        ),
    )
    assert response.status_code == 409
    assert b"synthetic conflict" not in response.data


def test_postgresql_unavailable_maps_to_503(client, monkeypatch):
    import mercadolab.catalog as catalog

    def unavailable(*args, **kwargs):
        raise psycopg.OperationalError("synthetic secret connection detail")

    monkeypatch.setattr(catalog, "query", unavailable)
    response = client.get("/")
    assert response.status_code == 503
    assert b"synthetic secret" not in response.data

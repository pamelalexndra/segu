import importlib
import pytest
from werkzeug.security import generate_password_hash

@pytest.fixture
def auth_app(monkeypatch):
    """Dobles explícitos: estas pruebas NO validan SQL ni PostgreSQL."""
    module = importlib.import_module("mercadolab")
    users = {
        1: dict(
            id=1,
            name="Ana",
            email="ana@demo.invalid",
            role="buyer",
            active=True,
            password_hash=generate_password_hash("password-demo-123"),
        )
    }
    writes = []

    def query(sql, args=(), one=False):
        if "FROM users" in sql:
            if not one:
                return []
            result = (
                next((u for u in users.values() if u["email"] == args[0]), None)
                if "email=%s" in sql
                else users.get(args[0])
            )
            return result if result and result["active"] else None
        if one:
            return None
        return []

    class Connection:
        def commit(self):
            pass

        def rollback(self):
            pass

    for name in (
        "mercadolab",
        "mercadolab.auth",
        "mercadolab.catalog",
        "mercadolab.buyer",
        "mercadolab.seller",
        "mercadolab.admin",
        "mercadolab.products",
    ):
        target = importlib.import_module(name)
        monkeypatch.setattr(target, "query", query)
        if hasattr(target, "get_db"):
            monkeypatch.setattr(target, "get_db", lambda: Connection())
        if hasattr(target, "execute"):
            monkeypatch.setattr(
                target, "execute", lambda sql, args=(): writes.append((sql, args)) or 2
            )
    app = module.create_app({"TESTING": True, "SECRET_KEY": "test-secret-" * 4})
    return app, users, writes

@pytest.fixture
def client(auth_app):
    return auth_app[0].test_client()

def csrf(client):
    client.get("/login")
    with client.session_transaction() as session:
        return session["csrf"]

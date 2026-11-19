import pytest
from conftest import csrf

def test_public_pages_and_headers(client):
    for route in ("/", "/catalog", "/login", "/register"):
        response = client.get(route)
        assert response.status_code == 200
        assert b"MercadoLab" in response.data
        assert response.headers["X-Content-Type-Options"] == "nosniff"
        assert "frame-ancestors 'none'" in response.headers["Content-Security-Policy"]

def test_missing_csrf_is_rejected(client, auth_app):
    assert client.post("/register", data={"name": "Ana"}).status_code == 400
    assert not auth_app[2]

def test_registration_always_buyer_and_hashes_password(client, auth_app):
    token = csrf(client)
    response = client.post(
        "/register",
        data=dict(
            csrf=token,
            name="Nueva",
            email="new@demo.invalid",
            password="Password-demo-123!",
            confirm_password="Password-demo-123!",
            role="admin",
        ),
    )
    assert response.status_code == 302
    sql, args = auth_app[2][0]
    assert "'buyer'" in sql
    assert args[2] != "Password-demo-123!"


def test_registration_rejects_short_password(client, auth_app):
    response = client.post(
        "/register",
        data=dict(
            csrf=csrf(client), name="Nueva", email="new@demo.invalid", password="short"
        ),
    )
    assert response.status_code == 400
    assert not auth_app[2]


@pytest.mark.parametrize(
    "email,password",
    [("ana@demo.invalid", "wrong"), ("missing@demo.invalid", "dummy-password")],
)
def test_invalid_login(client, email, password):
    assert (
        client.post(
            "/login", data=dict(csrf=csrf(client), email=email, password=password)
        ).status_code
        == 401
    )
    with client.session_transaction() as session:
        assert "uid" not in session


def test_login_rotates_session_and_logout(client):
    token = csrf(client)
    with client.session_transaction() as session:
        session["cart"] = {"1": 2}
    response = client.post(
        "/login",
        data=dict(csrf=token, email="ana@demo.invalid", password="password-demo-123"),
    )
    assert response.status_code == 302
    with client.session_transaction() as session:
        assert session["uid"] == 1
        assert session["csrf"] != token
        assert "cart" not in session
        token = session["csrf"]
    assert client.post("/logout", data={"csrf": token}).status_code == 302
    with client.session_transaction() as session:
        assert "uid" not in session


@pytest.mark.parametrize(
    "role,allowed,denied",
    [
        ("buyer", "/buyer", "/admin"),
        ("seller", "/seller", "/buyer"),
        ("admin", "/admin", "/seller"),
    ],
)
def test_roles_enforced_server_side(client, auth_app, role, allowed, denied):
    auth_app[1][1]["role"] = role
    with client.session_transaction() as session:
        session["uid"] = 1
    assert client.get(allowed).status_code == 200
    assert client.get(denied).status_code == 403


def test_anonymous_and_revoked_accounts(client, auth_app):
    assert client.get("/admin").status_code == 302
    with client.session_transaction() as session:
        session["uid"] = 1
    auth_app[1][1]["active"] = False
    assert client.get("/buyer").status_code == 302


def test_xss_name_is_escaped(client, auth_app):
    auth_app[1][1]["name"] = "<script>alert(1)</script>"
    with client.session_transaction() as session:
        session["uid"] = 1
    response = client.get("/buyer")
    assert b"<script>alert(1)</script>" not in response.data
    assert b"&lt;script&gt;" in response.data


def test_unicode_csrf_is_rejected(client):
    assert client.post("/logout", data={"csrf": "?"}).status_code == 400


@pytest.mark.parametrize("method", ["put", "patch", "delete"])
def test_unsafe_methods_require_csrf(client, method):
    assert getattr(client, method)("/logout").status_code == 400

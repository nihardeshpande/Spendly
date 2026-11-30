"""Step 2 & 3 — registration and login tests."""

import pytest

from database.db import seed_db


@pytest.fixture
def client(app):
    with app.app_context():
        seed_db()
    return app.test_client()


def test_register_page_renders(client):
    response = client.get("/register")
    assert response.status_code == 200
    assert b"Create your account" in response.data


def test_register_success(client):
    response = client.post(
        "/register",
        data={"name": "New User", "email": "new@example.com", "password": "password123"},
    )
    assert response.status_code == 302
    assert response.headers["Location"].endswith("/profile")

    with client.session_transaction() as sess:
        assert sess["user_id"] == 2  # demo user is 1


def test_register_duplicate_email(client):
    client.post(
        "/register",
        data={"name": "User One", "email": "dup@example.com", "password": "password123"},
    )
    response = client.post(
        "/register",
        data={"name": "User Two", "email": "dup@example.com", "password": "password123"},
    )
    assert response.status_code == 200
    assert b"Email already registered" in response.data


def test_register_missing_name(client):
    response = client.post(
        "/register",
        data={"email": "test@example.com", "password": "password123"},
    )
    assert response.status_code == 200
    assert b"Name is required" in response.data


def test_register_missing_email(client):
    response = client.post(
        "/register",
        data={"name": "Test User", "password": "password123"},
    )
    assert response.status_code == 200
    assert b"Email is required" in response.data


def test_register_invalid_email(client):
    response = client.post(
        "/register",
        data={"name": "Test User", "email": "not-an-email", "password": "password123"},
    )
    assert response.status_code == 200
    assert b"Invalid email address" in response.data


def test_register_short_password(client):
    response = client.post(
        "/register",
        data={"name": "Test User", "email": "test@example.com", "password": "short"},
    )
    assert response.status_code == 200
    assert b"Password must be at least 8 characters" in response.data


def test_register_email_trimmed_and_lowercased(client):
    response = client.post(
        "/register",
        data={"name": "Test User", "email": "  User@Ex.COM ", "password": "password123"},
    )
    assert response.status_code == 302

    with client.session_transaction() as sess:
        assert sess["user_id"] == 2

    # Verify stored email is lowercased
    with client.application.app_context():
        from database.db import get_db
        row = get_db().execute("SELECT email FROM users WHERE id = ?", (2,)).fetchone()
        assert row["email"] == "user@ex.com"


def test_register_preserves_name_email_on_error(client):
    response = client.post(
        "/register",
        data={"name": "Test User", "email": "test@example.com", "password": "short"},
    )
    assert response.status_code == 200
    assert b'value="Test User"' in response.data
    assert b'value="test@example.com"' in response.data


def test_register_password_not_logged_or_returned(client):
    response = client.post(
        "/register",
        data={"name": "Test User", "email": "test@example.com", "password": "secret123"},
    )
    assert b"secret123" not in response.data


def test_login_page_renders(client):
    response = client.get("/login")
    assert response.status_code == 200
    assert b"Welcome back" in response.data


def test_login_with_valid_credentials(client):
    response = client.post(
        "/login",
        data={"email": "demo@spendly.test", "password": "spendly123"},
    )
    assert response.status_code == 302
    assert response.headers["Location"].endswith("/profile")

    with client.session_transaction() as sess:
        assert sess["user_id"] == 1


def test_login_with_wrong_password(client):
    response = client.post(
        "/login",
        data={"email": "demo@spendly.test", "password": "wrong"},
    )
    assert response.status_code == 200
    assert b"Invalid email or password" in response.data


def test_login_with_unknown_email(client):
    response = client.post(
        "/login",
        data={"email": "nobody@spendly.test", "password": "spendly123"},
    )
    assert response.status_code == 200
    assert b"Invalid email or password" in response.data

    with client.session_transaction() as sess:
        assert "user_id" not in sess


def test_login_email_is_case_and_space_tolerant(client):
    response = client.post(
        "/login",
        data={"email": "  demo@spendly.test ", "password": "spendly123"},
    )
    assert response.status_code == 302
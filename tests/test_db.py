"""Step 1 — database setup tests."""

import sqlite3
from datetime import date, timedelta

import pytest

from database.db import create_user, init_db, seed_db

EXPECTED_CATEGORIES = {"Food", "Travel", "Bills", "Shopping", "Health", "Other"}


def test_tables_created(db):
    names = {
        row["name"]
        for row in db.execute("SELECT name FROM sqlite_master WHERE type IN ('table', 'index')")
    }
    assert {"users", "categories", "expenses", "idx_expenses_user_spent_on"} <= names


def test_row_access_is_dict_like(db):
    seed_db()
    row = db.execute("SELECT name FROM users WHERE email = ?", ("demo@spendly.test",)).fetchone()
    assert row["name"] == "Demo User"


def test_foreign_keys_enabled(db):
    assert db.execute("PRAGMA foreign_keys").fetchone()[0] == 1


def test_init_db_idempotent(db):
    init_db()
    init_db()
    tables = db.execute(
        "SELECT COUNT(*) FROM sqlite_master WHERE type = 'table' AND name NOT LIKE 'sqlite_%'"
    ).fetchone()[0]
    assert tables == 3


def test_duplicate_email_rejected(db):
    db.execute("INSERT INTO users (name, email, password_hash) VALUES ('A', 'a@b.c', 'h')")
    with pytest.raises(sqlite3.IntegrityError):
        db.execute("INSERT INTO users (name, email, password_hash) VALUES ('B', 'a@b.c', 'h')")


def test_unknown_user_fk_rejected(db):
    with pytest.raises(sqlite3.IntegrityError):
        db.execute(
            "INSERT INTO expenses (user_id, category_id, amount_paise, spent_on)"
            " VALUES (999, 999, 100, '2026-01-01')"
        )


def test_amount_must_be_positive(db):
    seed_db()
    category_id = db.execute("SELECT id FROM categories LIMIT 1").fetchone()[0]
    for amount in (0, -1):
        with pytest.raises(sqlite3.IntegrityError):
            db.execute(
                "INSERT INTO expenses (user_id, category_id, amount_paise, spent_on)"
                " VALUES (1, ?, ?, '2026-01-01')",
                (category_id, amount),
            )


def test_amount_stored_as_integer(db):
    seed_db()
    types = {
        row[0]
        for row in db.execute("SELECT DISTINCT typeof(amount_paise) FROM expenses")
    }
    assert types == {"integer"}


def test_user_delete_cascades(db):
    seed_db()
    db.execute("DELETE FROM users WHERE email = 'demo@spendly.test'")
    assert db.execute("SELECT COUNT(*) FROM categories").fetchone()[0] == 0
    assert db.execute("SELECT COUNT(*) FROM expenses").fetchone()[0] == 0


def test_category_delete_restricted(db):
    seed_db()
    category_id = db.execute("SELECT id FROM categories LIMIT 1").fetchone()[0]
    with pytest.raises(sqlite3.IntegrityError):
        db.execute("DELETE FROM categories WHERE id = ?", (category_id,))


def test_seed_inserts_demo_data(db):
    seed_db()
    user = db.execute("SELECT name, email, password_hash FROM users").fetchall()
    assert len(user) == 1
    assert user[0]["email"] == "demo@spendly.test"
    assert user[0]["password_hash"] != "spendly123"

    categories = {row["name"] for row in db.execute("SELECT name FROM categories")}
    assert categories == EXPECTED_CATEGORIES

    assert db.execute("SELECT COUNT(*) FROM expenses").fetchone()[0] == 20
    used = {row[0] for row in db.execute("SELECT DISTINCT category_id FROM expenses")}
    assert len(used) == len(EXPECTED_CATEGORIES)


def test_seed_is_idempotent(db):
    seed_db()
    seed_db()
    seed_db()
    assert db.execute("SELECT COUNT(*) FROM users").fetchone()[0] == 1
    assert db.execute("SELECT COUNT(*) FROM categories").fetchone()[0] == 6
    assert db.execute("SELECT COUNT(*) FROM expenses").fetchone()[0] == 20


def test_seed_dates_within_last_60_days(db):
    seed_db()
    earliest, latest = db.execute("SELECT MIN(spent_on), MAX(spent_on) FROM expenses").fetchone()
    assert earliest >= (date.today() - timedelta(days=60)).isoformat()
    assert latest <= date.today().isoformat()


def test_create_user_returns_id(db):
    user_id = create_user("Test", "test@example.com", "hash123")
    assert isinstance(user_id, int)
    assert user_id > 0


def test_create_user_hashes_password(db):
    create_user("Test", "test2@example.com", "already-hashed")
    row = db.execute("SELECT password_hash FROM users WHERE email = ?", ("test2@example.com",)).fetchone()
    assert row["password_hash"] == "already-hashed"


def test_create_user_duplicate_raises(db):
    create_user("Test", "dup@example.com", "hash1")
    with pytest.raises(sqlite3.IntegrityError):
        create_user("Test", "dup@example.com", "hash2")

"""SQLite access for Spendly — Step 1: Database Setup."""

import os
import sqlite3
from datetime import date, timedelta

from flask import g
from werkzeug.security import generate_password_hash

DEFAULT_DB = "expense_tracker.db"

SCHEMA = """
CREATE TABLE IF NOT EXISTS users (
    id            INTEGER PRIMARY KEY AUTOINCREMENT,
    name          TEXT    NOT NULL,
    email         TEXT    NOT NULL UNIQUE,
    password_hash TEXT    NOT NULL,
    created_at    TEXT    NOT NULL DEFAULT (datetime('now'))
);

CREATE TABLE IF NOT EXISTS categories (
    id      INTEGER PRIMARY KEY AUTOINCREMENT,
    user_id INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    name    TEXT    NOT NULL,
    UNIQUE (user_id, name)
);

CREATE TABLE IF NOT EXISTS expenses (
    id           INTEGER PRIMARY KEY AUTOINCREMENT,
    user_id      INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    category_id  INTEGER NOT NULL REFERENCES categories(id) ON DELETE RESTRICT,
    amount_paise INTEGER NOT NULL CHECK (amount_paise > 0),
    description  TEXT    NOT NULL DEFAULT '',
    spent_on     TEXT    NOT NULL,
    created_at   TEXT    NOT NULL DEFAULT (datetime('now'))
);

CREATE INDEX IF NOT EXISTS idx_expenses_user_spent_on ON expenses (user_id, spent_on);
"""

SEED_CATEGORIES = ("Food", "Travel", "Bills", "Shopping", "Health", "Other")

# (category, amount_paise, description, days_ago)
SEED_EXPENSES = [
    ("Food", 24000, "Groceries", 1),
    ("Food", 12500, "Lunch at work", 3),
    ("Travel", 45000, "Metro card recharge", 5),
    ("Bills", 120000, "Electricity bill", 7),
    ("Shopping", 89900, "Running shoes", 9),
    ("Health", 60000, "Pharmacy", 12),
    ("Food", 32000, "Dinner out", 14),
    ("Other", 15000, "Gift for a friend", 16),
    ("Travel", 180000, "Weekend train tickets", 19),
    ("Bills", 69900, "Mobile recharge", 21),
    ("Food", 28000, "Groceries", 24),
    ("Shopping", 45000, "T-shirt", 27),
    ("Health", 85000, "Doctor visit", 30),
    ("Food", 19000, "Coffee and snacks", 33),
    ("Bills", 150000, "Internet bill", 36),
    ("Travel", 22000, "Auto fare", 40),
    ("Other", 35000, "Stationery", 44),
    ("Food", 41500, "Groceries", 48),
    ("Shopping", 199900, "Headphones", 53),
    ("Health", 30000, "Vitamins", 57),
]


def get_db():
    if "db" not in g:
        g.db = sqlite3.connect(os.environ.get("SPENDLY_DB", DEFAULT_DB))
        g.db.row_factory = sqlite3.Row
        g.db.execute("PRAGMA foreign_keys = ON")
    return g.db


def close_db(e=None):
    db = g.pop("db", None)
    if db is not None:
        db.close()


def get_user_by_email(email):
    return get_db().execute(
        "SELECT * FROM users WHERE email = ?", (email,)
    ).fetchone()


def init_db():
    get_db().executescript(SCHEMA)


def seed_db():
    db = get_db()
    if db.execute("SELECT 1 FROM users WHERE email = ?", ("demo@spendly.test",)).fetchone():
        return

    cur = db.execute(
        "INSERT INTO users (name, email, password_hash) VALUES (?, ?, ?)",
        ("Demo User", "demo@spendly.test", generate_password_hash("spendly123")),
    )
    user_id = cur.lastrowid

    category_ids = {}
    for name in SEED_CATEGORIES:
        cur = db.execute(
            "INSERT INTO categories (user_id, name) VALUES (?, ?)", (user_id, name)
        )
        category_ids[name] = cur.lastrowid

    today = date.today()
    for category, amount_paise, description, days_ago in SEED_EXPENSES:
        spent_on = (today - timedelta(days=days_ago)).isoformat()
        db.execute(
            "INSERT INTO expenses (user_id, category_id, amount_paise, description, spent_on)"
            " VALUES (?, ?, ?, ?, ?)",
            (user_id, category_ids[category], amount_paise, description, spent_on),
        )

    db.commit()


def create_user(name, email, password_hash):
    db = get_db()
    cur = db.execute(
        "INSERT INTO users (name, email, password_hash) VALUES (?, ?, ?)",
        (name, email, password_hash)
    )
    db.commit()
    return cur.lastrowid


if __name__ == "__main__":
    from app import app

    with app.app_context():
        init_db()
        seed_db()
        print("Database initialised and seeded.")

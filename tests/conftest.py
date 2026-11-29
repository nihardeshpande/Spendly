"""Test fixtures: every test gets its own throwaway SQLite file."""

import os
import sys
import tempfile

# Point the import-time init_db()/seed_db() in app.py at a scratch file
# before app is imported, so the developer's expense_tracker.db is untouched.
os.environ["SPENDLY_DB"] = os.path.join(tempfile.mkdtemp(), "import-scratch.db")

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

import pytest

from app import app as flask_app
from database.db import get_db, init_db


@pytest.fixture
def app(tmp_path, monkeypatch):
    db_path = tmp_path / "test.db"
    monkeypatch.setenv("SPENDLY_DB", str(db_path))
    with flask_app.app_context():
        init_db()
        yield flask_app


@pytest.fixture
def db(app):
    with app.app_context():
        yield get_db()

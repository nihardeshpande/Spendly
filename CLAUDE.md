# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

## What this is

"Spendly" — a Flask starter app for a step-by-step expense-tracker course. The UI shell (landing, auth pages, legal pages, CSS) is complete; the backend is intentionally stubbed out with numbered "Step N" placeholders that are meant to be filled in one at a time. Route bodies like `"Profile page — coming in Step 4"` are the lesson plan, not dead code — don't delete them; replace them as their step is implemented.

| Step | Where | Status |
|------|-------|--------|
| 1 Database setup | `database/db.py` | done |
| 2 Register POST | `app.py:/register` + `database/db.py:create_user()` | done |
| 3 Login/Logout | `app.py:/login`, `/logout` + `db.py:get_user_by_email()`, `verify_password()` | login done, logout placeholder |
| 4 Profile | `app.py:profile` | placeholder |
| 7–9 Expense add/edit/delete | `app.py:add_expense` / `edit_expense` / `delete_expense` | placeholder |

## Project Architecture

### Design Decisions

| Decision | Rationale |
|----------|-----------|
| **Raw SQLite (no ORM)** | Learning focus; keeps schema visible; minimal dependencies |
| **Flask `session` for auth** | Built-in, signed cookies, no extra lib (Flask-Login) |
| **Paise (integer) for money** | Avoids floating-point errors; ₹1 = 100 paise |
| **Single `app.py` (no blueprints)** | Tutorial simplicity; all routes visible in one file |
| **Vanilla CSS/JS, no build** | Zero config; works offline; easy to read/modify |
| **CSS custom properties** | Theming via `:root` vars; dark mode ready; no preprocessor |
| **Template inheritance** | DRY layouts via `base.html` blocks |

### Extension Points (Future Steps)

| Step | Component | Integration Point |
|------|-----------|-------------------|
| 2 | Register POST | `app.py:/register` + `database/db.py:create_user()` |
| 3 | Login/Logout | `app.py:/login`, `/logout` + `db.py:get_user_by_email()`, `verify_password()` |
| 4 | Profile | `app.py:/profile` + `db.py:get_user_expenses_summary()` |
| 5 | Categories CRUD | New routes + `db.py` category methods |
| 6 | Expense list | `app.py:/expenses` + `db.py:get_expenses(user_id, filters)` |
| 7–9 | Expense CRUD | `app.py:/expenses/*` + `db.py` expense methods |

---

## Layout

- The git repo is this directory (`expense-tracker/expense-tracker/`), not the parent folder. The parent holds a shared `venv/`, chat history, and screenshots that are not part of the app — ignore them.
- Flask app: `app.py` (all routes, port **5001**, `debug=True`).
- Templates extend `templates/base.html`, which defines `title`, `content`, `head`, and `scripts` blocks and renders the global navbar/footer. New pages need `{% extends "base.html" %}`.
- `static/css/style.css` is one hand-written stylesheet driven by CSS custom properties on `:root` (`--ink`, `--paper`, `--accent`, `--radius-*`, `--font-display`/`--font-body`). Style new UI by composing those variables and existing classes rather than hard-coded colors or new frameworks.
- `static/js/main.js` is plain ES5-ish vanilla JS (no build step, no framework, IIFE per feature). Follow that pattern.
- Branding is India-oriented (₹ amounts, "Track every rupee"); sample data in `landing.html` reflects this.

## Commands

The virtualenv lives one level up, at `../venv` (already created):

```powershell
# from expense-tracker/expense-tracker/
..\venv\Scripts\python -m pip install -r requirements.txt   # flask, werkzeug, pytest, pytest-flask
..\venv\Scripts\python app.py                                # serve on http://127.0.0.1:5001
```

There are no tests yet. pytest + pytest-flask are installed and are the intended test stack; once a `tests/` package exists, run them with:

```powershell
..\venv\Scripts\python -m pytest                          # all tests
..\venv\Scripts\python -m pytest tests/test_auth.py::test_login   # single test
```

## Backend state and gotchas

- `database/db.py` is a comment-only stub describing the intended API — implement `get_db()` (SQLite connection, `row_factory`, foreign keys on), `init_db()` (`CREATE TABLE IF NOT EXISTS`), and `seed_db()`. Postgres/ORMs are out of scope; the project standard is SQLite in `expense_tracker.db` (gitignored).
- `login.html` and `register.html` both POST to their own URL, but `app.py` currently registers only GET routes for `/login` and `/register` — submissions will 405 until POST handlers exist. They expect form fields `email`/`password` (login) and `name`/`email`/`password` (register), and render an `error` template variable on failure.
- Passwords should be hashed with `werkzeug.security` (werkzeug is pinned for this), and auth is session-based via Flask's `session`; no extensions beyond flask/werkzeug have been added.
- `templates/terms.html` and `templates/privacy.html` are static legal pages; keep them in sync if features change what data is collected.


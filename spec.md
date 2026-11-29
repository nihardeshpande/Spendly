# Spendly — Product & Technical Spec

A single-user-per-account expense tracker built with Flask and SQLite. This spec describes the finished app (Steps 1–9). Section 1 is the current state; everything after is the target.

---

## 1. Current state (baseline)

Implemented: landing page, register/login pages (GET only), terms, privacy, full CSS.       
Stubbed: `database/db.py`, all auth POST handlers, logout, profile, all expense routes.

Known gaps that this spec closes:

| Gap | Where |
|---|---|
| No POST handler for `/register` or `/login` (forms currently 405) | `app.py` |
| Navbar always shows "Sign in / Get started", even when logged in | `templates/base.html` |
| No `SECRET_KEY` set, so `session` cannot be used yet | `app.py` |
| No money formatting helper — ₹/Indian grouping is hand-written in `landing.html` | — |
| No tests | `tests/` |

---

## 2. Stack & constraints (fixed — do not change)

| Constraint | Value |
|---|---|
| Framework | Flask 3.1.3, Werkzeug 3.1.6 (pinned in `requirements.txt`) |
| Database | SQLite file `expense_tracker.db` (gitignored), raw `sqlite3`, **no ORM** |
| Auth | Flask signed-cookie `session` + `werkzeug.security` password hashing. No Flask-Login. |
| Money | **Integer paise** in the DB. ₹1 = 100 paise. Never store floats. |
| Currency | **INR (₹) only.** No currency column, no conversion, no `$`. |
| Structure | Single `app.py`, no blueprints. Templates extend `base.html`. |
| Frontend | Vanilla HTML/CSS/JS, no build step. Style via existing CSS custom properties in `static/css/style.css`. |
| Server | `127.0.0.1:5001`, `debug=True` locally. |

---

## 3. Data model

All timestamps are UTC ISO-8601 text (`datetime('now')`). Dates are `YYYY-MM-DD` strings so `BETWEEN` range filters work lexically.

### `users`

| Column | Type | Constraints |
|---|---|---|
| `id` | INTEGER | PK AUTOINCREMENT |
| `name` | TEXT | NOT NULL |
| `email` | TEXT | NOT NULL, UNIQUE, stored lowercased |
| `password_hash` | TEXT | NOT NULL |
| `created_at` | TEXT | NOT NULL DEFAULT `datetime('now')` |

### `categories`

| Column | Type | Constraints |
|---|---|---|
| `id` | INTEGER | PK AUTOINCREMENT |
| `user_id` | INTEGER | NOT NULL → `users(id)` ON DELETE CASCADE |
| `name` | TEXT | NOT NULL, UNIQUE per `(user_id, name)` |

Categories are per-user. New accounts get the seed set: Food, Travel, Bills, Shopping, Health, Other.

### `expenses`

| Column | Type | Constraints |
|---|---|---|
| `id` | INTEGER | PK AUTOINCREMENT |
| `user_id` | INTEGER | NOT NULL → `users(id)` ON DELETE CASCADE |
| `category_id` | INTEGER | NOT NULL → `categories(id)` ON DELETE RESTRICT |
| `amount_paise` | INTEGER | NOT NULL, CHECK `> 0` |
| `description` | TEXT | NOT NULL DEFAULT `''` |
| `spent_on` | TEXT | NOT NULL, `YYYY-MM-DD` |
| `created_at` | TEXT | NOT NULL DEFAULT `datetime('now')` |

Index: `(user_id, spent_on)` — every list/filter query is scoped to one user and a date range.

### `database/db.py` API (Step 1)

```python
get_db()          # sqlite3.connect('expense_tracker.db'); row_factory = sqlite3.Row;
                  # PRAGMA foreign_keys = ON; use flask.g so one connection per request
init_db()         # CREATE TABLE IF NOT EXISTS for all three tables + index
seed_db()         # one demo user (demo@spendly.test / password "spendly123") with
                  # ~20 expenses across the last 60 days, all categories used
```

`seed_db()` must be idempotent: skip if the demo user already exists.

---

## 4. Routes

Legend: 🔒 = requires login (redirects to `/login` if `session["user_id"]` is absent, preserving the original target via `?next=`).

| Route | Method | State | Behaviour |
|---|---|---|---|
| `/` | GET | exists | Landing page. No auth. |
| `/register` | GET | exists | Sign-up form. |
| `/register` | POST | **Step 2** | Validates, creates user + seed categories, logs them in, redirects `/profile`. |
| `/login` | GET | exists | Sign-in form. |
| `/login` | POST | **Step 3** | Verifies credentials, sets session, redirects `/profile` (or `next`). |
| `/logout` | POST | **Step 3** | Clears session, redirects `/`. Navbar submits a form, not a link. |
| `/profile` | GET 🔒 | **Step 4** | Summary: this-month total, budget left if set, transaction count, top 3 categories, 5 most recent expenses. |
| `/categories` | GET 🔒 | **Step 5** | List categories with per-category totals. |
| `/categories` | POST 🔒 | **Step 5** | Create a category. |
| `/categories/<id>/delete` | POST 🔒 | **Step 5** | Delete; refused with an error if any expense references it. |
| `/expenses` | GET 🔒 | **Step 6** | Paginated list (20/page), optional `from`, `to`, `category_id` filters, sorted `spent_on DESC, id DESC`. |
| `/expenses/add` | GET+POST 🔒 | **Step 7** | Form: amount (₹), category, date (default today), description. |
| `/expenses/<id>/edit` | GET+POST 🔒 | **Step 8** | Same form pre-filled; 404 if the expense isn't the current user's. |
| `/expenses/<id>/delete` | POST 🔒 | **Step 9** | Deletes; 404 if not the current user's. Redirects to `/expenses`. |
| `/terms`, `/privacy` | GET | exists | Static legal pages. |

Every mutating route is `POST` only. Every query filters on `user_id` from the session — never trust an id from the form.

---

## 5. Validation & error states

Errors re-render the form with the `error` template variable (already supported by `register.html` / `login.html`) — no flash messages, no JS-only errors.

**Register**

| Rule | Message |
|---|---|
| Name after `.strip()` is empty | "Please enter your name." |
| Email missing `@` / no `.` after it | "Please enter a valid email address." |
| Password shorter than 8 | "Password must be at least 8 characters." |
| Email already exists (case-insensitive) | "An account with that email already exists." |

**Login** — one generic message for both unknown email and wrong password: "Incorrect email or password." (Don't leak which accounts exist.)

**Expense form**

| Rule | Message |
|---|---|
| Amount not parseable as a number | "Enter a valid amount." |
| Amount ≤ 0 | "Amount must be greater than zero." |
| Amount has > 2 decimal places | round to nearest paise, don't error |
| Category missing or not owned by user | "Choose a category." |
| Date not valid `YYYY-MM-DD` | "Enter a valid date." |
| Date in the future | "Date can't be in the future." |

---

## 6. Money handling

- **Input:** parse `"1,234.50"` → strip commas → `Decimal` → round half-up to paise → `int(Decimal * 100)`.
- **Storage:** `amount_paise` integer.
- **Display:** a single Jinja filter, `app.jinja_env.filters["rupees"]`, converting paise to `₹1,23,456.78` (Indian grouping: last 3 digits, then groups of 2). Register it once in `app.py`; use it in every template. Remove the hard-coded strings' duplication only where templates are already being edited — `landing.html` mock data may stay literal.
- **Aggregates:** sum in SQL (`SUM(amount_paise)`), format at render.
- **Seeded demo data** takes a starting month budget of `₹25,000` to make the profile page meaningful.

---

## 7. UI behaviour

- **Navbar (in `base.html`)** becomes session-aware: logged out → "Sign in / Get started"; logged in → links to Profile, Expenses, Categories, and a POST logout button. One conditional block, no duplication of nav markup.
- **Auth guard** returns a redirect (302) for pages, so navigation always lands somewhere sensible.
- **Empty states:** `/expenses` with no rows shows "No expenses yet — add your first one." with a button to `/expenses/add`. `/profile` with no data shows zeros, not blank cards.
- **Delete confirmation:** a plain `onsubmit="return confirm(...)"` on the delete forms. No modal framework.
- **Responsive:** must stay usable at 375 px width; reuse `main.js` IIFE pattern for anything interactive (existing modal already follows it).

---

## 8. Tests (pytest + pytest-flask)

Create `tests/conftest.py` with a fixture giving each test a fresh temp SQLite DB (override the DB path, call `init_db()`). Test files map 1:1 to steps:

| File | Must cover |
|---|---|
| `test_db.py` | tables created, FKs enforced (deleting a user cascades expenses), seed is idempotent |
| `test_auth.py` | register success, duplicate email, short password, login success/failure, logout clears session, 🔒 routes redirect when logged out |
| `test_expenses.py` | add round-trips paise exactly (`₹1,234.50` → `123450`), validation errors, user A cannot read/edit/delete user B's expense (404), filters by date + category, pagination |

Run: `..\venv\Scripts\python -m pytest`

---

## 9. Acceptance criteria (definition of done)

1. A new visitor can register, log in, log an expense, see it on `/profile`, edit it, and delete it — in one session, no errors.
2. Re-running `init_db()` + `seed_db()` on an existing DB is safe.
3. No SQL query in the codebase is missing a `user_id` filter on expenses/categories.
4. Money never appears as a float in Python or in SQL; displayed amounts always use `₹` and correct grouping.
5. `pytest` passes; `python app.py` serves the app on port 5001 from a clean clone after `pip install -r requirements.txt`.

---

## 10. Non-goals

Multi-currency, exchange rates, recurring expenses, budgets-alerts, CSV import/export, password reset, email verification, OAuth, categories shared between users, REST API/JSON endpoints, JS framework or build step. Also out of scope: changing the pinned dependency set.

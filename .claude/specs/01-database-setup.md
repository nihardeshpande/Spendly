# Spec Document

## 1. Overview

Replace the stub in `database/db.py` with a working SQLite implementation.

This step establishes the **data layer foundation** for the Spendly application.

All future features (authentication, profile, expense tracking) depend on this being correctly implemented.

---

## 2. Depends on

Nothing — this is the first step.

---

## 3. Routes

- No new routes
- Existing placeholder routes in `app.py` remain unchanged

---

## 4. Database Schema

---

### A. users

| Column | Type | Constraints |
| --- | --- | --- |
| id | INTEGER | Primary key, autoincrement |
| name | TEXT | Not null |
| email | TEXT | Unique, not null |
| password_hash | TEXT | Not null |
| created_at | TEXT | Default datetime('now') |

---

### B. categories

| Column | Type | Constraints |
| --- | --- | --- |
| id | INTEGER | Primary key, autoincrement |
| user_id | INTEGER | Foreign key → users.id ON DELETE CASCADE, not null |
| name | TEXT | Not null, UNIQUE per (user_id, name) |

Categories are per-user (Step 5 adds category CRUD).

---

### C. expenses

| Column | Type | Constraints |
| --- | --- | --- |
| id | INTEGER | Primary key, autoincrement |
| user_id | INTEGER | Foreign key → users.id ON DELETE CASCADE, not null |
| category_id | INTEGER | Foreign key → categories.id ON DELETE RESTRICT, not null |
| amount_paise | INTEGER | Not null, CHECK amount_paise > 0 |
| description | TEXT | Not null, default '' |
| spent_on | TEXT | Not null (YYYY-MM-DD format) |
| created_at | TEXT | Default datetime('now') |

Index: `(user_id, spent_on)` — every list/filter query is scoped to one user and a date range.

---

## 5. Functions to Implement (`database/db.py`)

---

### A. `get_db()`

- Opens connection to `expense_tracker.db` in project root (gitignored)
- Sets:
    - `row_factory = sqlite3.Row`
    - `PRAGMA foreign_keys = ON`
- Returns the connection

---

### B. `init_db()`

- Creates all three tables + the `(user_id, spent_on)` index using `CREATE TABLE IF NOT EXISTS`
- Safe to call multiple times
- Ensures schema is ready before app usage

---

### C. `seed_db()`

- Checks if the demo user already exists
    - If yes → return early (no duplication; real signups don't block seeding)
- Inserts one demo user:
    - name: Demo User
    - email: demo@spendly.test
    - password: spendly123 (hashed using `werkzeug`)
    - Gets the seed categories: Food, Travel, Bills, Shopping, Health, Other
- Inserts **20 sample expenses**:
    - All linked to demo user
    - Every category used
    - Dates spread across the last 60 days

---

## 6. Changes to `app.py`

- Import:
    - `get_db`
    - `init_db`
    - `seed_db`
- Call `init_db()` and `seed_db()` inside `app.app_context()` on startup
- Ensure DB is ready before routes are used

---

## 7. Files to Change

- `database/db.py` → implement all functions
- `app.py` → add imports and startup calls

---

## 8. Files to Create

- None

---

## 9. Dependencies

- No new pip packages
- Use:
    - `sqlite3` (standard library)
    - `werkzeug.security` (already installed)

---

## 10. Categories (Fixed List)

Seed every new account with exactly these values:

- Food
- Travel
- Bills
- Shopping
- Health
- Other

---

## 11. Rules for Implementation

- No ORMs (no SQLAlchemy)
- Use **parameterized queries only**
- Never use string formatting in SQL
- Enable `PRAGMA foreign_keys = ON` on every connection
- Store `amount_paise` as an INTEGER (₹1 = 100 paise), never a float
- Hash passwords using:

    ```
    from werkzeug.security import generate_password_hash
    ```
- `seed_db()` must prevent duplicate inserts
- Dates must follow **YYYY-MM-DD format consistently**

---

## 12. Expected Behavior

- `get_db()` returns a working connection with:
    - dictionary-like row access
    - foreign key enforcement enabled
- `init_db()`:
    - creates tables safely
    - does not fail on repeated runs
- `seed_db()`:
    - inserts demo data only once
    - does not duplicate records on multiple runs
- Database enforces:
    - unique email constraint
    - valid foreign key relationships

---

## 13. Error Handling Expectations

- Inserting duplicate email → should fail (UNIQUE constraint)
- Inserting expense with invalid `user_id` → should fail (foreign key constraint)
- Invalid queries → should raise clear errors for debugging

---

## 14. Definition of Done

- [ ] Database file is created on app startup
- [ ] All three tables + index exist with correct schema and constraints
- [ ] Demo user exists with hashed password
- [ ] 20 sample expenses exist across all six categories
- [ ] No duplicate seed data on repeated runs
- [ ] App starts without errors
- [ ] Foreign key enforcement works
- [ ] All queries use parameterized SQL

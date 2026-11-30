# Feature Specification: User Registration (Step 2)

---

## Feature Overview

| Field | Value |
|-------|-------|
| **Feature Number** | 02 |
| **Feature Name** | Registration |
| **Purpose** | Allow new users to create an account so they can track their expenses |
| **Problem Statement** | Currently `/register` only renders the form (GET). Submitting the form 405s because no POST handler exists. Users cannot create accounts. |
| **Expected Outcome** | Users can register with name, email, and password. On success they are logged in (session created), shown with a success message and redirected to `/profile`. On failure the form re-renders with an error message. |

---

## Scope

### Included
- POST `/register` handler in `app.py`
- `create_user(name, email, password_hash)` in `database/db.py`
- Validation: required fields, email format, password length (≥8), duplicate email
- Password hashing via `werkzeug.security.generate_password_hash`
- Session creation on success (same as login)
- Tests for all success and failure paths

### Excluded
- Email verification / confirmation flow
- Password strength meter (client-side only)
- "Remember me" / persistent sessions
- OAuth / social login

### Constraints
- Must follow existing patterns: raw SQLite, Flask `session`, paise for money (not applicable here), vanilla templates
- Reuse existing `base.html` / `register.html` templates (no new HTML)
- Reuse existing error rendering (`{{ error }}` in template)
- No new dependencies beyond `flask`, `werkzeug`, `pytest`

---

## User Stories

| ID | Story | Acceptance Criteria |
|----|-------|---------------------|
| US-1 | As a new user, I want to create an account with my name, email, and password so I can start tracking expenses. | Valid submission → session created → redirect to `/profile` |
| US-2 | As a user, I want to see a clear error if the email is already registered so I know to sign in instead. | Duplicate email → form re-renders with "Email already registered" |
| US-3 | As a user, I want validation errors for missing/invalid fields so I can correct them. | Missing name/email/password, invalid email format, password < 8 chars → form re-renders with specific error |
| US-4 | As a user, I want whitespace in my email to be ignored so accidental spaces don't cause errors. | `"  user@example.com  "` treated as `"user@example.com"` |

---

## Functional Requirements

| ID | Requirement |
|----|-------------|
| FR-1 | `POST /register` accepts form fields `name`, `email`, `password` |
| FR-2 | `name` is required, trimmed, 1–100 chars |
| FR-3 | `email` is required, trimmed, valid email format (basic regex), lowercased for storage |
| FR-4 | `password` is required, minimum 8 characters |
| FR-5 | On validation failure: re-render `register.html` with `error` message, preserve submitted `name` and `email` (not password) |
| FR-6 | On duplicate email: re-render with error `"Email already registered"` |
| FR-7 | On success: hash password with `generate_password_hash`, insert user, create session (`session["user_id"] = new_id`), redirect to `/profile` |
| FR-8 | `database.db.create_user(name, email, password_hash)` returns new user `id` or raises `sqlite3.IntegrityError` on duplicate email |
| FR-9 | All DB operations use parameterized queries |

---

## Non-Functional Requirements

| Category | Requirement |
|----------|-------------|
| Security | Passwords never logged, only hashed values stored; SQL injection prevented via parameterized queries; generic error for duplicate email (doesn't reveal which emails exist — but here the error *does* say "Email already registered" because that's standard UX for registration, unlike login) |
| Performance | Single DB round-trip for insert; negligible |
| Reliability | `UNIQUE` constraint on `users.email` is the source of truth; app-level check is a convenience |
| Accessibility | Form uses semantic HTML (`label`/`input`), error announced via `auth-error` div; preserved values help screen-reader users |

---

## User Flow

```mermaid
flowchart TD
    A[GET /register] --> B[Render register.html]
    B --> C[User fills form]
    C --> D[POST /register]
    D --> E{Validation OK?}
    E -- No --> F[Re-render with error + preserved name/email]
    E -- Yes --> G{Email unique?}
    G -- No --> F
    G -- Yes --> H[Hash password]
    H --> I[INSERT user]
    I --> J[session[user_id] = new_id]
    J --> K[Redirect /profile]
```

---

## UI/UX Requirements

### Screen: `/register` (existing `templates/register.html`)

- **No HTML changes required** — template already has:
  - `error` block (`{% if error %}`)
  - Form fields: `name`, `email`, `password`
  - POST to `/register`
  - Link to `/login`

### States

| State | Behavior |
|-------|----------|
| Initial (GET) | Empty form, no error, autofocus on `name` |
| Validation error | Red error banner, `name` and `email` pre-filled, `password` empty |
| Duplicate email | Red error banner "Email already registered", fields preserved |
| Success | Redirect (no flash message in this step) |

### Responsive
- Uses existing CSS (`auth-section`, `auth-card`, `form-group`, `form-input`, `btn-submit`) — already mobile-friendly via CSS custom properties.

---

## Backend Requirements

### Routes

| Method | Path | Handler | Notes |
|--------|------|---------|-------|
| GET | `/register` | Existing — renders template | Already done |
| POST | `/register` | New — `register()` in `app.py` | Implements FR-1 through FR-7 |

### Database Function

| Function | Location | Signature |
|----------|----------|-----------|
| `create_user` | `database/db.py` | `create_user(name: str, email: str, password_hash: str) -> int` |

Returns the new user's `id`. Raises `sqlite3.IntegrityError` if email exists (UNIQUE constraint).

---

## Database Requirements

No schema changes. The `users` table already exists with:
- `id` (PK)
- `name` (NOT NULL)
- `email` (NOT NULL, UNIQUE)
- `password_hash` (NOT NULL)
- `created_at` (DEFAULT now)

The UNIQUE constraint on `email` enforces FR-6 at the DB level.

---

## API Contract

### POST `/register`

| Field | Type | Required | Validation |
|-------|------|----------|------------|
| name | string | yes | 1–100 chars after trim |
| email | string | yes | valid email format, lowercased |
| password | string | yes | ≥ 8 chars |

**Success (302)**
- Headers: `Location: /profile`
- Cookie: `session` with `user_id`

**Failure (200)**
- Body: `register.html` with `error` populated
- Fields `name` and `email` pre-filled from request

---

## Edge Cases

| Scenario | Expected Behavior |
|----------|-------------------|
| Email with leading/trailing spaces | Trimmed before validation and storage |
| Email differing only by case | Lowercased; `user@Ex.com` == `user@ex.com` → duplicate |
| Very long name (>100 chars) | Validation error |
| Password exactly 8 chars | Accepted |
| SQL injection attempt in name/email | Neutralized by parameterized query |
| Concurrent registration with same email | DB UNIQUE constraint catches it; app re-renders with error |
| User already logged in visits `/register` | Still allows registration (no redirect); could be improved later |

---

## Security Considerations

| Risk | Mitigation |
|------|------------|
| Password stored in plaintext | `generate_password_hash` (PBKDF2 with SHA-256 by default) |
| SQL injection | Parameterized queries only; no string interpolation |
| Email enumeration | Registration explicitly tells user "Email already registered" — acceptable for registration UX; login uses generic message |
| Session fixation | `session.clear()` before setting new `user_id` (not strictly needed for fresh registration but good hygiene) |
| Weak passwords | Minimum 8 chars enforced; no further complexity requirements in this step |

---

## Testing Requirements

### Unit / Integration Tests (pytest + pytest-flask)

| Test | Description |
|------|-------------|
| `test_register_page_renders` | GET `/register` returns 200, contains "Create your account" |
| `test_register_success` | POST valid data → 302 to `/profile`, session has `user_id`, user in DB with hashed password |
| `test_register_duplicate_email` | POST same email twice → second returns 200 with "Email already registered" |
| `test_register_missing_name` | POST without name → error "Name is required" |
| `test_register_missing_email` | POST without email → error "Email is required" |
| `test_register_invalid_email` | POST "not-an-email" → error "Invalid email address" |
| `test_register_short_password` | POST 7-char password → error "Password must be at least 8 characters" |
| `test_register_email_trimmed_and_lowercased` | POST `"  User@Ex.COM "` → stored as `user@ex.com` |
| `test_register_preserves_name_email_on_error` | POST invalid → re-rendered form has `name` and `email` values |
| `test_register_password_not_logged_or_returned` | Verify response never contains raw password |

### Database Tests (extend `test_db.py`)

| Test | Description |
|------|-------------|
| `test_create_user_returns_id` | `create_user` returns integer ID |
| `test_create_user_hashes_password` | Stored `password_hash` != plain password |
| `test_create_user_duplicate_raises` | Second call with same email raises `IntegrityError` |

---

## Implementation Plan

| Phase | Tasks | Verify |
|-------|-------|--------|
| 1 | Add `create_user(name, email, password_hash)` to `database/db.py` | `pytest tests/test_db.py::test_create_user_returns_id -xvs` |
| 2 | Add POST handler to `/register` in `app.py` (import `create_user`, `generate_password_hash`) | `pytest tests/test_auth.py::test_register_success -xvs` |
| 3 | Add validation logic and error messages | All validation tests pass |
| 4 | Write tests in `tests/test_auth.py` and extend `tests/test_db.py` | Full test suite passes (`pytest -q`) |
| 5 | Update `CLAUDE.md` Step 2 status to "done" | `grep -A2 'Step 2' CLAUDE.md` |

---

## Acceptance Criteria

- [ ] `GET /register` renders the form (already works)
- [ ] `POST /register` with valid data creates user, sets session, redirects to `/profile`
- [ ] Duplicate email shows "Email already registered"
- [ ] Missing name/email/password shows appropriate error
- [ ] Invalid email format shows "Invalid email address"
- [ ] Password < 8 chars shows "Password must be at least 8 characters"
- [ ] Email is trimmed and lowercased
- [ ] Submitted `name` and `email` are preserved on validation error
- [ ] Password is hashed (not stored in plaintext)
- [ ] All new tests pass
- [ ] Existing tests still pass
- [ ] `CLAUDE.md` updated

---

## Specification File

**Path**: `C:\Users\Nihar\OneDrive\Desktop\expense-tracker\expense-tracker\.claude\specs\02-registration.md`

---

## Summary

This specification covers **Step 2: Registration** for the Spendly expense tracker. It adds a POST handler to `/register`, a `create_user` database function, validation, and tests. No schema changes are needed — the `users` table and its UNIQUE email constraint already exist. The implementation follows the project's existing patterns: raw SQLite, Flask sessions, werkzeug password hashing, and vanilla templates.
# Task 5 — API Testing with Postman

## Overview

`Daraz_Clone_API.postman_collection.json` tests all five Daraz Clone REST endpoints (`app/api.py`):

| Method | Endpoint | Auth |
|--------|----------|------|
| GET | `/api/products` | none |
| GET | `/api/products/<id>` | none |
| POST | `/api/products` | admin session |
| PUT | `/api/products/<id>` | admin session |
| DELETE | `/api/products/<id>` | admin session |

The collection has **15 requests in 4 folders**. All four HTTP methods are used; every request checks its status code, and every request that returns a body also checks selected response fields.

| # | Folder | Request | Expected | Type |
|---|--------|---------|----------|------|
| 1 | Auth | Reset Session (logout) | 200 | setup |
| 2 | Auth | Get Login Page (CSRF token) | 200, token saved | setup |
| 3 | Auth | Login as Admin | 200/302, logged in | setup |
| 4 | Public Reads | GET All Products | 200, `products[]` + `count` | positive |
| 5 | Public Reads | GET Product by ID | 200, same id | positive |
| 6 | Public Reads | GET Nonexistent Product | **404** | **negative** |
| 7 | Admin Writes | Logout (become anonymous) | 200 | setup |
| 8 | Admin Writes | POST Create Product (anonymous) | **401** | **negative** |
| 9 | Admin Writes | Get Login Page again (CSRF token) | 200 | setup |
| 10 | Admin Writes | Re-Login as Admin | 200/302 | setup |
| 11 | Admin Writes | POST Create Product (admin) | 201, id saved | positive |
| 12 | Admin Writes | POST Create Product, validation failure | **400** + `details` | **negative** |
| 13 | Admin Writes | PUT Update Product (partial) | 200, only price/stock changed | positive |
| 14 | Admin Writes | DELETE Product | 200 | positive |
| 15 | Verification | GET Deleted Product | 404 | positive (confirms the delete) |

Requests run top to bottom and pass values along through environment variables:
- **#2 and #9** save the login form's token as `{{csrf_token}}`.
- **#4** saves `{{first_product_id}}`.
- **#11** saves `{{created_product_id}}`, which **#13–#15** use.

No ids are hardcoded except the deliberately nonexistent `999999`.

## Prerequisites

- Daraz Clone running at `http://localhost:5000` (`python run.py` from the project root)
- Database seeded: `database/schema.sql`, then `python database/seed_admin.py`, which creates the admin `admin@daraz.local` / `admin123`
- For the command-line run: Node.js and Newman (see below)

## Import into Postman

1. Open Postman → **Import** → drop in both `Daraz_Clone_API.postman_collection.json` and `Daraz_Clone_Local.postman_environment.json`.
2. Select the environment **"Daraz Clone — Local"** in the environment dropdown at the top right.
3. Open the collection → **Run** (Collection Runner) → keep the default order → **Run Daraz Clone API**.
4. Make sure Postman's cookie handling is on (it is by default). The collection depends on the session cookie set at login.

## Run from the command line with Newman

Install once:

```bash
npm install -g newman newman-reporter-html
```

Run from the project root, with the app running:

```bash
newman run testing/task-5-postman/Daraz_Clone_API.postman_collection.json \
  -e testing/task-5-postman/Daraz_Clone_Local.postman_environment.json \
  --reporters cli,html \
  --reporter-html-export testing/task-5-postman/results/newman-report.html
```

The same command on one line, for Windows PowerShell:

```powershell
newman run testing/task-5-postman/Daraz_Clone_API.postman_collection.json -e testing/task-5-postman/Daraz_Clone_Local.postman_environment.json --reporters cli,html --reporter-html-export testing/task-5-postman/results/newman-report.html
```

## Expected run outcome

**15 requests, 39 assertions, all PASS** (0 failed), taking about 2–3 seconds.

Recorded run (29 November 2026, Newman 6.2.3, Node.js 24.18.0):
- `results/newman-cli-output.txt`: the console output
- `results/newman-report.html`: the HTML report

The collection was run twice in a row with identical results. It leaves no data behind: the product it creates is deleted again by request #14.

## Known notes

- **Logging in takes two requests.** `/login` is a normal web form with CSRF protection, so posting only an email and password returns **400**. Each login is therefore preceded by `GET /login`, whose test script reads the hidden `csrf_token` from the page into `{{csrf_token}}`; the login POST then sends it. The `/api/*` routes themselves need **no CSRF token**, because CSRF is exempted on the API write endpoints.
- **The anonymous 401 test** (#8) comes after a **Logout** request (#7) that ends the admin session. A **re-login** (#9–#10) then restores it, so the rest of the collection runs cleanly in order. A logout request is used instead of clearing the cookie jar from a script, because the Postman app only lets scripts clear cookies after the domain is allow-listed (Cookies → Domains Allowlist). The logout works the same everywhere without setup.
- **The first request logs out any session left from an earlier run,** so the collection always starts from the same anonymous state. You can run it repeatedly.
- **Admin credentials are in plain text** in the environment file (the password is marked as a `secret` variable) for local testing only. **Do not commit production credentials.**
- **Status checks on login:** the login requests accept 200 or 302. Postman and Newman follow the redirect after a successful login, so the final status is normally 200. A further test confirms the admin is really logged in: the navbar greeting is present and there's no "Invalid email or password." message.
- **The `DEP0176` warning** that Newman prints under Node.js 24 comes from Newman itself and doesn't affect the results.

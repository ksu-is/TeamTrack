# Sports Management System

A beginner-friendly Flask web application for a college Project-Based Learning (PBL) assignment.

* **Module 1 – Player registration and management:** register, validate, search, edit and delete players.
* **Module 2 – Sports and gym equipment purchasing:** product catalogue, cart, checkout, order history and an
  administrator area to manage products and stock.

**Stack:** Python Flask, Flask-SQLAlchemy (SQLite), Flask-WTF (CSRF protection), Bootstrap 5, Jinja2, pytest.

> **Honest status note.** The code was written and syntax-checked, and the validation helpers were checked
> separately, but the full application and the pytest suite had **not been executed** when this package was
> prepared (the build environment had no internet access to install Flask-SQLAlchemy and pytest).
> Run the steps below on your machine. If anything fails, record it as a defect (see `docs/JIRA_PLAN.md`),
> fix it and retest. Do not report test results you have not observed.

---

## 1. Project structure

```
sports_management_system/
    app.py                 application factory, CLI commands (init-db, seed, create-admin)
    config.py              settings (secret key from environment variable)
    extensions.py          db and CSRF objects shared by all modules
    models.py              Player, Product, Order, OrderItem, AdminUser
    utils.py               money helpers (rupees <-> integer paise)
    validators.py          server-side validation for players, checkout, products
    services.py            cart helpers and the order transaction
    routes_players.py      Module 1 routes
    routes_shop.py         Module 2 routes (catalogue, cart, checkout, orders)
    routes_admin.py        admin login and product management
    seed.py                idempotent sample products
    requirements.txt  pytest.ini  README.md
    templates/             16 Jinja2 templates
    static/css/style.css   theme   static/images/  local SVG product images
    tests/                 conftest.py + test_players / test_products / test_cart / test_orders / test_admin
    docs/                  manual test cases, JIRA plan, sprint plan, boundary scenarios, screenshot guide
    sample_data/           example player and equipment records
```

## 2. Database design

| Table | Key columns | Rules |
|---|---|---|
| `players` | id (PK), player_code (unique, `PLY-0001`), full_name, age, gender, contact, email (unique), sport, registration_date | age CHECK 5-100 |
| `products` | id (PK), name (unique), category, description, price_paise, stock, image | price_paise >= 0, stock >= 0 |
| `orders` | id (PK), order_number (unique), submission_token (unique), customer_name, contact, address, subtotal_paise, delivery_paise, total_paise, created_at | totals >= 0 |
| `order_items` | id (PK), order_id (FK -> orders), product_id (FK -> products), product_name, unit_price_paise, quantity, line_total_paise | quantity > 0; name and price are copied at purchase time |
| `admin_users` | id (PK), username (unique), password_hash | password stored only as a PBKDF2-SHA256 hash |

Money is stored as **integer paise** (100 paise = Rs 1), so totals never use floating-point arithmetic.
Delivery fee: Rs 99, free for orders of Rs 2000 or more (change in `config.py`).

## 3. Setup on Windows (PowerShell, VS Code)

Open the project folder in VS Code, open the terminal (`Ctrl + ~`, choose PowerShell) and run:

```powershell
# 1. Create and activate a virtual environment
python -m venv venv
.\venv\Scripts\Activate.ps1
```
If PowerShell blocks the script, run once: `Set-ExecutionPolicy -Scope CurrentUser RemoteSigned`, then activate again.

```powershell
# 2. Install dependencies
python -m pip install --upgrade pip
pip install -r requirements.txt

# 3. Set a secret key for this terminal session (never commit it)
$env:SECRET_KEY = python -c "import secrets; print(secrets.token_hex(32))"

# 4. Initialise the database (creates instance\sports.db; the app also does this automatically)
flask --app app init-db

# 5. Add the 25 sample products (safe to run again - no duplicates; a new empty database is also seeded automatically on first run)
flask --app app seed

# 6. Create the first administrator (you will be asked for a password: 8+ characters)
flask --app app create-admin --username admin

# 7. Run the app, then open http://127.0.0.1:5000
flask --app app run --debug

# 8. Run the automated tests (in a second terminal with the venv activated)
python -m pytest -v
```

Notes
* Bootstrap is loaded from the jsdelivr CDN, so the first page load needs internet. Product images are local SVG files.
* If you do not set `SECRET_KEY`, a random one is used for that run (you are logged out when the server restarts).
* To start again from an empty database, stop the server and delete `instance\sports.db`.
* There is no hardcoded admin password. Administrators exist only after you run `create-admin`.

## 4. Using the application

| Page | URL |
|---|---|
| Home dashboard | `/` |
| Players (search, edit, delete) | `/players` |
| Register a player | `/players/new` |
| Equipment catalogue | `/equipment` |
| Cart / Checkout | `/cart`, `/checkout` |
| Orders (your orders + lookup by order number and contact) | `/orders` |
| Admin login / dashboard / products / orders | `/admin/login`, `/admin`, `/admin/products`, `/admin/orders` |

Customers do not need an account. Orders placed in a browser appear under **Orders** for that browser; any order can be
found again with its order number and the contact number used at checkout. Administrators can see all orders.

## 5. Security and reliability features

* CSRF tokens on every form (Flask-WTF); delete/logout/cart actions accept POST only.
* Parameterised queries through the SQLAlchemy ORM; Jinja2 auto-escapes user text.
* Admin passwords hashed (PBKDF2-SHA256); admin routes require login; `next` redirects limited to local paths.
* Prices and stock are read from the database on the server; submitted price fields are ignored.
* Order creation is one transaction: stock is reduced with a conditional `UPDATE ... WHERE stock >= qty`, then the order
  is saved. Any failure rolls back everything. A one-time checkout token (unique in the database) blocks duplicate orders.
* Database errors are caught, rolled back and shown as friendly messages.

## 6. Example records

See `sample_data/sample_players.csv` and `sample_data/sample_equipment.csv`. Sample products are inserted by `seed.py`.
Example player to type into the form: Aarav Sharma, 22, Male, 9876543210, aarav@example.com, Cricket.

## 7. Testing

* Automated: `python -m pytest -v` (tests in `tests/`). Each test uses its own temporary database.
* Manual: open `docs/manual_test_cases.csv` in Excel. Columns *Actual Result* and *Status* are intentionally blank.
  Run each case, write what you really observed and set the status to Pass or Fail.
* Defects: follow `docs/JIRA_PLAN.md`, section "Defect handling".

## 8. Other documents

* `docs/JIRA_PLAN.md` – epics, stories, tasks, subtasks, sprint plan, defect workflow
* `docs/BOUNDARY_SCENARIOS.md` – validation and boundary test ideas
* `docs/SCREENSHOT_GUIDE.md` – what to capture for the PBL report
# TeamTrack
A multi-sport athlete performance tracking website built with Python and Flask

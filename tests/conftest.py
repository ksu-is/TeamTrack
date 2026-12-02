"""Shared fixtures. Every test gets its own temporary SQLite database."""
import pytest

from app import create_app
from extensions import db
from models import AdminUser, Product
from seed import seed_products

ADMIN_USER = "admin"
ADMIN_PASSWORD = "S3cure-pass!"

VALID_PLAYER = {
    "full_name": "Aarav Sharma", "age": "22", "gender": "Male", "contact": "9876543210",
    "email": "aarav@example.com", "sport": "Cricket", "registration_date": "2024-01-15",
}
VALID_CHECKOUT = {
    "customer_name": "Riya Patel", "contact": "9123456780",
    "address": "12 Lake Road, Nagpur, Maharashtra 440001",
}


def build_app(tmp_path, csrf=False):
    app = create_app({
        "TESTING": True,
        "WTF_CSRF_ENABLED": csrf,
        "SECRET_KEY": "test-secret-key",
        "SQLALCHEMY_DATABASE_URI": "sqlite:///" + str(tmp_path / "test.db"),
    })
    return app


def _dispose(app):
    with app.app_context():
        db.session.remove()
        db.engine.dispose()


@pytest.fixture
def app(tmp_path):
    app = build_app(tmp_path)
    yield app
    _dispose(app)


@pytest.fixture
def csrf_app(tmp_path):
    app = build_app(tmp_path, csrf=True)
    yield app
    _dispose(app)


@pytest.fixture
def client(app):
    return app.test_client()


@pytest.fixture
def seeded(app):
    """Seed the sample products (inside the app context) and return the app."""
    with app.app_context():
        seed_products()
    return app


@pytest.fixture
def product_id(seeded):
    """Callable: product_id('Speed Skipping Rope') -> database id."""
    def lookup(name):
        with seeded.app_context():
            return Product.query.filter_by(name=name).one().id
    return lookup


@pytest.fixture
def stock_of(seeded):
    def lookup(name):
        with seeded.app_context():
            return Product.query.filter_by(name=name).one().stock
    return lookup


@pytest.fixture
def admin_user(app):
    with app.app_context():
        admin = AdminUser(username=ADMIN_USER)
        admin.set_password(ADMIN_PASSWORD)
        db.session.add(admin)
        db.session.commit()


@pytest.fixture
def admin_client(seeded, admin_user):
    client = seeded.test_client()
    resp = client.post("/admin/login", data={"username": ADMIN_USER, "password": ADMIN_PASSWORD})
    assert resp.status_code == 302
    return client


def text(response):
    return response.get_data(as_text=True)


def add_to_cart(client, pid, qty=1, **extra):
    return client.post(f"/cart/add/{pid}", data={"quantity": str(qty), **extra})


def do_checkout(client, **overrides):
    """GET the checkout page (creates the one-time token) then submit the form."""
    client.get("/checkout")
    with client.session_transaction() as sess:
        token = sess.get("checkout_token", "")
    data = {**VALID_CHECKOUT, "checkout_token": token, **overrides}
    return client.post("/checkout", data=data)

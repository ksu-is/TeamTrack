"""Administrator area: access control, login, product management, password hashing."""
import pytest

from conftest import ADMIN_PASSWORD, ADMIN_USER, VALID_PLAYER, add_to_cart, do_checkout, text
from extensions import db
from models import AdminUser, Product
from seed import SAMPLE_PRODUCTS

ROPE = "Speed Skipping Rope"

NEW_PRODUCT = {"name": "Boxing Gloves 12 oz", "category": "Boxing",
               "description": "Padded 12 oz training gloves with hook-and-loop strap.",
               "price": "999.50", "stock": "12", "image": "placeholder.svg"}


@pytest.mark.parametrize("path", ["/admin", "/admin/products", "/admin/products/new",
                                  "/admin/products/1/edit", "/admin/orders"])
def test_admin_pages_redirect_anonymous_visitors_to_login(seeded, client, path):
    resp = client.get(path)
    assert resp.status_code == 302 and "/admin/login" in resp.headers["Location"]


def test_admin_post_routes_are_protected(seeded, client, product_id):
    pid = product_id(ROPE)
    assert client.post("/admin/products/new", data=NEW_PRODUCT).status_code == 302
    assert client.post(f"/admin/products/{pid}/delete").status_code == 302
    assert client.post(f"/admin/products/{pid}/stock", data={"stock": "999"}).status_code == 302
    with seeded.app_context():
        assert Product.query.filter_by(name=NEW_PRODUCT["name"]).first() is None
        product = db.session.get(Product, pid)
        assert product is not None and product.stock == 4


def test_login_fails_with_wrong_password(seeded, admin_user, client):
    resp = client.post("/admin/login", data={"username": ADMIN_USER, "password": "wrong"})
    assert resp.status_code == 200 and "Invalid username or password" in text(resp)
    assert client.get("/admin").status_code == 302


def test_login_fails_for_unknown_user(seeded, admin_user, client):
    resp = client.post("/admin/login", data={"username": "nobody", "password": ADMIN_PASSWORD})
    assert "Invalid username or password" in text(resp)


def test_login_and_logout(seeded, admin_user, client):
    resp = client.post("/admin/login", data={"username": ADMIN_USER, "password": ADMIN_PASSWORD})
    assert resp.status_code == 302
    assert client.get("/admin").status_code == 200
    client.post("/admin/logout")
    assert client.get("/admin").status_code == 302


def test_login_does_not_redirect_to_external_sites(seeded, admin_user, client):
    resp = client.post("/admin/login?next=//evil.example.com",
                       data={"username": ADMIN_USER, "password": ADMIN_PASSWORD})
    assert "evil.example.com" not in resp.headers["Location"]


def test_admin_password_is_stored_hashed(seeded, admin_user):
    with seeded.app_context():
        admin = AdminUser.query.one()
        assert admin.password_hash != ADMIN_PASSWORD
        assert ADMIN_PASSWORD not in admin.password_hash
        assert admin.check_password(ADMIN_PASSWORD) and not admin.check_password("nope")


def test_admin_can_add_product(admin_client, seeded):
    resp = admin_client.post("/admin/products/new", data=NEW_PRODUCT)
    assert resp.status_code == 302
    with seeded.app_context():
        product = Product.query.filter_by(name="Boxing Gloves 12 oz").one()
        assert product.price_paise == 99950 and product.stock == 12
    assert "Boxing Gloves 12 oz" in text(admin_client.get("/equipment"))


@pytest.mark.parametrize("field,value", [("name", ""), ("name", "Speed Skipping Rope"),
                                         ("price", "0"), ("price", "-5"), ("price", "abc"),
                                         ("stock", "-1"), ("stock", "1.5"), ("stock", ""),
                                         ("description", "short"), ("image", "../../secret.txt")])
def test_invalid_product_data_is_rejected(admin_client, seeded, field, value):
    resp = admin_client.post("/admin/products/new", data={**NEW_PRODUCT, field: value})
    assert resp.status_code == 200                      # form is shown again with errors
    with seeded.app_context():
        assert Product.query.count() == len(SAMPLE_PRODUCTS)   # nothing was added


def test_admin_can_edit_product(admin_client, seeded, product_id):
    pid = product_id(ROPE)
    data = {**NEW_PRODUCT, "name": ROPE, "price": "299", "stock": "10"}
    assert admin_client.post(f"/admin/products/{pid}/edit", data=data).status_code == 302
    with seeded.app_context():
        product = db.session.get(Product, pid)
        assert (product.price_paise, product.stock) == (29900, 10)


def test_admin_can_update_stock(admin_client, seeded, product_id, stock_of):
    admin_client.post(f"/admin/products/{product_id(ROPE)}/stock", data={"stock": "50"})
    assert stock_of(ROPE) == 50
    admin_client.post(f"/admin/products/{product_id(ROPE)}/stock", data={"stock": "-4"})
    assert stock_of(ROPE) == 50


def test_admin_can_delete_unordered_product(admin_client, seeded, product_id):
    pid = product_id(ROPE)
    assert admin_client.post(f"/admin/products/{pid}/delete").status_code == 302
    with seeded.app_context():
        assert db.session.get(Product, pid) is None


def test_product_in_past_orders_cannot_be_deleted(admin_client, seeded, product_id):
    pid = product_id(ROPE)
    shopper = seeded.test_client()
    add_to_cart(shopper, pid, 1)
    do_checkout(shopper)
    admin_client.post(f"/admin/products/{pid}/delete")
    with seeded.app_context():
        assert db.session.get(Product, pid) is not None


def test_admin_dashboard_and_order_list_render(admin_client, seeded, product_id):
    shopper = seeded.test_client()
    add_to_cart(shopper, product_id(ROPE), 1)
    do_checkout(shopper)
    assert "Admin dashboard" in text(admin_client.get("/admin"))
    assert "Riya Patel" in text(admin_client.get("/admin/orders"))


def test_csrf_blocks_forms_without_a_token(csrf_app):
    client = csrf_app.test_client()
    assert client.post("/players/new", data=VALID_PLAYER).status_code == 400
    assert client.post("/cart/add/1", data={"quantity": "1"}).status_code == 400
    assert client.post("/admin/login", data={"username": "a", "password": "b"}).status_code == 400


def test_home_dashboard_shows_counts(seeded, client):
    page = text(client.get("/"))
    assert "Registered players" in page and "Low-stock items" in page

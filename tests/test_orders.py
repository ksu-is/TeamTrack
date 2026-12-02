"""Checkout and order placement, including transaction rollback and duplicate protection."""
import pytest

import services
from conftest import VALID_CHECKOUT, add_to_cart, do_checkout, text
from extensions import db
from models import Order, OrderItem, Product

DUMBBELLS = "Hex Dumbbell Set 10 kg"   # Rs 1,499.00
ROPE = "Speed Skipping Rope"           # Rs 249.00, stock 4
BAT = "Kashmir Willow Cricket Bat"     # Rs 2,499.00, stock 9


def order_count(app):
    with app.app_context():
        return Order.query.count()


def test_successful_order_creation(seeded, client, product_id):
    add_to_cart(client, product_id(DUMBBELLS), 2)
    add_to_cart(client, product_id(ROPE), 1)
    resp = do_checkout(client)
    assert resp.status_code == 302
    assert "/orders/ORD-" in resp.headers["Location"]
    with seeded.app_context():
        order = Order.query.one()
        assert order.customer_name == "Riya Patel"
        assert order.subtotal_paise == 2 * 149900 + 24900
        assert order.delivery_paise == 0
        assert order.total_paise == 324700
        assert len(order.items) == 2
        assert OrderItem.query.count() == 2
    page = text(client.get(resp.headers["Location"]))
    assert "\u20b93,247.00" in page and "Riya Patel" in page


def test_order_number_is_unique_and_formatted(seeded, client, product_id):
    numbers = []
    for _ in range(2):
        add_to_cart(client, product_id(ROPE), 1)
        resp = do_checkout(client)
        numbers.append(resp.headers["Location"].rsplit("/", 1)[1])
    assert len(set(numbers)) == 2
    assert all(n.startswith("ORD-") for n in numbers)


def test_stock_is_reduced_after_order(seeded, client, product_id, stock_of):
    before = stock_of(DUMBBELLS)
    add_to_cart(client, product_id(DUMBBELLS), 3)
    do_checkout(client)
    assert stock_of(DUMBBELLS) == before - 3


def test_cart_is_cleared_after_order(seeded, client, product_id):
    add_to_cart(client, product_id(ROPE), 1)
    do_checkout(client)
    with client.session_transaction() as sess:
        assert sess.get("cart") == {}


def test_order_uses_server_prices_not_submitted_ones(seeded, client, product_id):
    add_to_cart(client, product_id(ROPE), 1)
    do_checkout(client, total="1", price="1", subtotal_paise="1")
    with seeded.app_context():
        order = Order.query.one()
        assert order.subtotal_paise == 24900
        assert order.total_paise == 24900 + 9900        # delivery fee below Rs 2000


def test_order_keeps_price_snapshot_when_product_price_changes(seeded, client, product_id):
    pid = product_id(ROPE)
    add_to_cart(client, pid, 1)
    do_checkout(client)
    with seeded.app_context():
        db.session.get(Product, pid).price_paise = 99999
        db.session.commit()
        assert OrderItem.query.one().unit_price_paise == 24900


@pytest.mark.parametrize("field,value,message", [
    ("customer_name", "", "Customer name is required."),
    ("customer_name", "R2D2!!", "Name must be"),
    ("contact", "", "Contact number is required."),
    ("contact", "12345", "valid 10-digit"),
    ("address", "", "Delivery address is required."),
    ("address", "too short", "between 10 and 300"),
])
def test_invalid_checkout_inputs_are_rejected(seeded, client, product_id, field, value, message):
    add_to_cart(client, product_id(ROPE), 1)
    resp = do_checkout(client, **{field: value})
    assert resp.status_code == 200
    assert message in text(resp)
    assert order_count(seeded) == 0


def test_checkout_with_empty_cart_redirects(seeded, client):
    resp = client.get("/checkout")
    assert resp.status_code == 302 and "/equipment" in resp.headers["Location"]


def test_checkout_with_missing_token_is_refused(seeded, client, product_id):
    add_to_cart(client, product_id(ROPE), 1)
    client.get("/checkout")
    resp = client.post("/checkout", data={**VALID_CHECKOUT, "checkout_token": "forged"})
    assert resp.status_code == 200 and "expired" in text(resp)
    assert order_count(seeded) == 0


def test_stock_removed_after_adding_to_cart_blocks_order(seeded, client, product_id, stock_of):
    pid = product_id(ROPE)
    add_to_cart(client, pid, 3)
    with seeded.app_context():
        db.session.get(Product, pid).stock = 1       # someone else bought most of it
        db.session.commit()
    resp = do_checkout(client)
    assert resp.status_code == 302 and "/cart" in resp.headers["Location"]
    assert order_count(seeded) == 0
    assert stock_of(ROPE) == 1


def test_failed_order_rolls_back_all_stock_changes(seeded, client, product_id, stock_of, monkeypatch):
    dumbbells_before, rope_before = stock_of(DUMBBELLS), stock_of(ROPE)
    add_to_cart(client, product_id(DUMBBELLS), 2)
    add_to_cart(client, product_id(ROPE), 1)

    def explode():
        raise RuntimeError("simulated failure after stock was reduced")

    monkeypatch.setattr(services, "generate_order_number", explode)
    resp = do_checkout(client)
    assert resp.status_code == 302 and "/cart" in resp.headers["Location"]
    assert order_count(seeded) == 0
    assert stock_of(DUMBBELLS) == dumbbells_before
    assert stock_of(ROPE) == rope_before
    with client.session_transaction() as sess:
        assert sess["cart"]                           # cart is kept so the customer can retry


def test_duplicate_submission_creates_only_one_order(seeded, client, product_id, stock_of):
    pid = product_id(ROPE)
    before = stock_of(ROPE)
    add_to_cart(client, pid, 1)
    client.get("/checkout")
    with client.session_transaction() as sess:
        token = sess["checkout_token"]
    data = {**VALID_CHECKOUT, "checkout_token": token}
    first = client.post("/checkout", data=data)
    second = client.post("/checkout", data=data)       # e.g. double click or browser refresh
    assert first.status_code == 302 and second.status_code == 302
    assert order_count(seeded) == 1
    assert stock_of(ROPE) == before - 1


def test_service_blocks_same_token_twice_and_keeps_stock_correct(seeded, product_id, stock_of):
    pid = product_id(ROPE)
    before = stock_of(ROPE)
    with seeded.test_request_context():
        customer = {"customer_name": "Riya Patel", "contact": "9123456780",
                    "address": "12 Lake Road, Nagpur 440001"}
        services.place_order(customer, {str(pid): 1}, "token-1")
        with pytest.raises(services.DuplicateOrderError):
            services.place_order(customer, {str(pid): 1}, "token-1")
    assert order_count(seeded) == 1
    assert stock_of(ROPE) == before - 1


def test_customer_only_sees_their_own_orders(seeded, product_id):
    buyer, stranger = seeded.test_client(), seeded.test_client()
    add_to_cart(buyer, product_id(ROPE), 1)
    location = do_checkout(buyer).headers["Location"]
    assert "ORD-" in text(buyer.get("/orders"))
    assert "ORD-" not in text(stranger.get("/orders"))
    assert stranger.get(location).status_code == 302          # redirected to the lookup form


def test_order_lookup_by_number_and_contact(seeded, product_id):
    buyer, other = seeded.test_client(), seeded.test_client()
    add_to_cart(buyer, product_id(ROPE), 1)
    number = do_checkout(buyer).headers["Location"].rsplit("/", 1)[1]
    wrong = other.post("/orders", data={"order_number": number, "contact": "9000000000"})
    assert wrong.status_code == 302 and wrong.headers["Location"].endswith("/orders")
    right = other.post("/orders", data={"order_number": number.lower(), "contact": "9123456780"})
    assert right.headers["Location"].endswith(number)
    assert number in text(other.get(right.headers["Location"]))


def test_orders_page_empty_state(seeded, client):
    assert "have not placed any orders" in text(client.get("/orders"))

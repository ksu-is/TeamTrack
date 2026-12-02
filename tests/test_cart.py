"""Shopping cart: add, update, remove, quantity validation and server-side totals."""
import pytest

from conftest import add_to_cart, text

DUMBBELLS = "Hex Dumbbell Set 10 kg"      # Rs 1,499.00, stock 25
ROPE = "Speed Skipping Rope"              # Rs 249.00, stock 4
TREADMILL = "Motorised Treadmill T200"    # stock 3
RACKET = "Badminton Racket Pro"           # stock 0


def cart_of(client):
    with client.session_transaction() as sess:
        return dict(sess.get("cart", {}))


def test_add_item_to_cart(seeded, client, product_id):
    resp = add_to_cart(client, product_id(ROPE), 2)
    assert resp.status_code == 302
    assert cart_of(client) == {str(product_id(ROPE)): 2}
    assert ROPE in text(client.get("/cart"))


def test_adding_same_item_twice_accumulates_quantity(seeded, client, product_id):
    add_to_cart(client, product_id(ROPE), 1)
    add_to_cart(client, product_id(ROPE), 2)
    assert cart_of(client)[str(product_id(ROPE))] == 3


def test_remove_item_from_cart(seeded, client, product_id):
    pid = product_id(ROPE)
    add_to_cart(client, pid, 1)
    assert client.post(f"/cart/remove/{pid}").status_code == 302
    assert cart_of(client) == {}
    assert "Your cart is empty" in text(client.get("/cart"))


def test_update_quantity(seeded, client, product_id):
    pid = product_id(DUMBBELLS)
    add_to_cart(client, pid, 1)
    client.post(f"/cart/update/{pid}", data={"quantity": "5"})
    assert cart_of(client)[str(pid)] == 5


@pytest.mark.parametrize("qty", ["0", "-1", "abc", "1.5", "100", "", " "])
def test_invalid_quantities_are_rejected_on_add(seeded, client, product_id, qty):
    resp = add_to_cart(client, product_id(DUMBBELLS), qty)
    assert resp.status_code == 302
    assert cart_of(client) == {}


@pytest.mark.parametrize("qty", ["0", "-3", "xyz", "2.5", "100"])
def test_invalid_quantities_are_rejected_on_update(seeded, client, product_id, qty):
    pid = product_id(DUMBBELLS)
    add_to_cart(client, pid, 2)
    client.post(f"/cart/update/{pid}", data={"quantity": qty})
    assert cart_of(client)[str(pid)] == 2


def test_cannot_add_more_than_stock(seeded, client, product_id):
    add_to_cart(client, product_id(TREADMILL), 4)          # stock is 3
    assert cart_of(client) == {}
    add_to_cart(client, product_id(TREADMILL), 3)
    add_to_cart(client, product_id(TREADMILL), 1)             # one more than stock allows
    assert cart_of(client)[str(product_id(TREADMILL))] == 3   # the extra unit was refused


def test_cannot_update_above_stock(seeded, client, product_id):
    pid = product_id(TREADMILL)
    add_to_cart(client, pid, 1)
    client.post(f"/cart/update/{pid}", data={"quantity": "4"})
    assert cart_of(client)[str(pid)] == 1


def test_out_of_stock_product_is_refused(seeded, client, product_id):
    add_to_cart(client, product_id(RACKET), 1)
    assert cart_of(client) == {}


def test_totals_with_delivery_fee(seeded, client, product_id):
    add_to_cart(client, product_id(ROPE), 1)          # 249.00 + 99.00 delivery
    page = text(client.get("/cart"))
    assert "\u20b9249.00" in page and "\u20b999.00" in page and "\u20b9348.00" in page


def test_totals_with_free_delivery(seeded, client, product_id):
    add_to_cart(client, product_id(DUMBBELLS), 2)     # 2 x 1499.00 = 2998.00
    add_to_cart(client, product_id(ROPE), 1)          # + 249.00 = 3247.00
    page = text(client.get("/cart"))
    assert "\u20b93,247.00" in page and "Free" in page


def test_client_submitted_prices_are_ignored(seeded, client, product_id):
    add_to_cart(client, product_id(ROPE), 1, price="1", price_paise="1", total="1")
    page = text(client.get("/cart"))
    assert "\u20b9348.00" in page

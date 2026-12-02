"""Shopping logic: cart helpers and the order-placement transaction."""
import secrets
import string
from datetime import datetime

from flask import current_app, session
from sqlalchemy import update
from sqlalchemy.exc import IntegrityError

from extensions import db
from models import Order, OrderItem, Product
from validators import parse_int


class OrderError(Exception):
    """A problem the customer should be told about (shown as a message)."""


class DuplicateOrderError(OrderError):
    """The same checkout form was submitted twice."""

    def __init__(self, order_number):
        super().__init__("This order was already placed.")
        self.order_number = order_number


# ---------- cart ----------
def get_cart():
    """The cart lives in the session as {"product_id": quantity}. Prices are NOT stored."""
    return dict(session.get("cart", {}))


def save_cart(cart):
    session["cart"] = cart
    session.modified = True


def parse_quantity(raw):
    qty = parse_int(raw)
    if qty is None or qty < 1 or qty > current_app.config["MAX_QTY_PER_ITEM"]:
        return None
    return qty


def delivery_fee(subtotal_paise):
    cfg = current_app.config
    if subtotal_paise == 0 or subtotal_paise >= cfg["FREE_DELIVERY_THRESHOLD_PAISE"]:
        return 0
    return cfg["DELIVERY_FEE_PAISE"]


def cart_lines(cart):
    """Return (lines, subtotal, delivery, total). Prices always come from the database."""
    ids = [int(pid) for pid in cart]
    products = {p.id: p for p in Product.query.filter(Product.id.in_(ids)).all()} if ids else {}
    lines, subtotal = [], 0
    for pid, qty in cart.items():
        product = products.get(int(pid))
        if product is None:
            continue  # product was deleted after being added
        line_total = product.price_paise * qty
        subtotal += line_total
        lines.append({"product": product, "quantity": qty, "line_total_paise": line_total,
                      "over_stock": qty > product.stock})
    delivery = delivery_fee(subtotal)
    return lines, subtotal, delivery, subtotal + delivery


# ---------- orders ----------
def generate_order_number():
    alphabet = string.ascii_uppercase + string.digits
    while True:
        suffix = "".join(secrets.choice(alphabet) for _ in range(6))
        number = f"ORD-{datetime.now():%Y%m%d}-{suffix}"
        if not Order.query.filter_by(order_number=number).first():
            return number


def place_order(customer, cart, token):
    """Create an order inside ONE transaction.

    1. Re-read every product from the database (server-side prices and stock).
    2. Reduce stock with a conditional UPDATE (only succeeds if enough stock remains).
    3. Create the order and its items, then commit.
    Any failure rolls everything back, so stock is never partly updated.
    """
    if not cart:
        raise OrderError("Your cart is empty.")
    max_qty = current_app.config["MAX_QTY_PER_ITEM"]
    try:
        wanted, subtotal = [], 0
        for pid, qty in cart.items():
            product = db.session.get(Product, int(pid))
            if product is None:
                raise OrderError("A product in your cart is no longer available.")
            if not isinstance(qty, int) or qty < 1 or qty > max_qty:
                raise OrderError(f"Invalid quantity for {product.name}.")
            if qty > product.stock:
                raise OrderError(f"Not enough stock for {product.name}: only {product.stock} available.")
            wanted.append((product, qty))
            subtotal += product.price_paise * qty

        delivery = delivery_fee(subtotal)

        for product, qty in wanted:
            result = db.session.execute(
                update(Product)
                .where(Product.id == product.id, Product.stock >= qty)
                .values(stock=Product.stock - qty)
            )
            if result.rowcount != 1:
                raise OrderError(f"Not enough stock for {product.name}. Please review your cart.")

        order = Order(
            order_number=generate_order_number(),
            submission_token=token,
            customer_name=customer["customer_name"],
            contact=customer["contact"],
            address=customer["address"],
            subtotal_paise=subtotal,
            delivery_paise=delivery,
            total_paise=subtotal + delivery,
        )
        for product, qty in wanted:
            order.items.append(OrderItem(
                product_id=product.id,
                product_name=product.name,
                unit_price_paise=product.price_paise,
                quantity=qty,
                line_total_paise=product.price_paise * qty,
            ))
        db.session.add(order)
        db.session.commit()
        return order
    except OrderError:
        db.session.rollback()
        raise
    except IntegrityError as exc:
        db.session.rollback()
        existing = Order.query.filter_by(submission_token=token).first() if token else None
        if existing:
            raise DuplicateOrderError(existing.order_number) from exc
        current_app.logger.exception("Order failed with an integrity error")
        raise OrderError("We could not place your order. Please try again.") from exc
    except Exception as exc:  # any unexpected failure: undo everything
        db.session.rollback()
        current_app.logger.exception("Order failed")
        raise OrderError("We could not place your order. Please try again.") from exc

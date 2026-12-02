"""Module 2: Equipment catalogue, cart, checkout and orders."""
from uuid import uuid4

from flask import (Blueprint, flash, redirect, render_template, request, session, url_for)

from extensions import db
from models import Order, Product
from services import (DuplicateOrderError, OrderError, cart_lines, get_cart, parse_quantity,
                      place_order, save_cart)
from validators import validate_checkout

shop_bp = Blueprint("shop", __name__)


def _remember_order(order):
    mine = list(session.get("my_orders", []))
    if order.id not in mine:
        mine.append(order.id)
    session["my_orders"] = mine


# ---------- catalogue ----------
@shop_bp.route("/equipment")
def equipment():
    q = request.args.get("q", "").strip()
    category = request.args.get("category", "").strip()
    query = Product.query
    if q:
        like = f"%{q}%"
        query = query.filter(Product.name.ilike(like) | Product.description.ilike(like))
    if category:
        query = query.filter(Product.category == category)
    products = query.order_by(Product.name).all()
    categories = [c for (c,) in db.session.query(Product.category).distinct().order_by(Product.category)]
    return render_template("equipment.html", products=products, q=q, category=category,
                           categories=categories)


@shop_bp.route("/equipment/<int:product_id>")
def product_details(product_id):
    product = db.get_or_404(Product, product_id)
    return render_template("product_details.html", product=product)


# ---------- cart ----------
@shop_bp.route("/cart")
def cart():
    lines, subtotal, delivery, total = cart_lines(get_cart())
    return render_template("cart.html", lines=lines, subtotal=subtotal, delivery=delivery,
                           total=total, blocked=any(l["over_stock"] for l in lines))


@shop_bp.route("/cart/add/<int:product_id>", methods=["POST"])
def cart_add(product_id):
    product = db.get_or_404(Product, product_id)
    back = redirect(url_for("shop.product_details", product_id=product.id))
    qty = parse_quantity(request.form.get("quantity", "1"))
    if qty is None:
        flash("Enter a quantity between 1 and 99.", "error")
        return back
    if product.stock < 1:
        flash(f"{product.name} is out of stock.", "error")
        return back
    cart = get_cart()
    current = cart.get(str(product.id), 0)
    if current + qty > product.stock:
        flash(f"Only {product.stock} of {product.name} in stock "
              f"(you already have {current} in your cart).", "error")
        return back
    if current + qty > 99:
        flash("You can order at most 99 of one item.", "error")
        return back
    cart[str(product.id)] = current + qty
    save_cart(cart)
    flash(f"Added {qty} x {product.name} to your cart.", "success")
    return redirect(request.form.get("next_page") == "cart" and url_for("shop.cart")
                    or url_for("shop.equipment"))


@shop_bp.route("/cart/update/<int:product_id>", methods=["POST"])
def cart_update(product_id):
    cart = get_cart()
    if str(product_id) not in cart:
        flash("That item is not in your cart.", "error")
        return redirect(url_for("shop.cart"))
    product = db.get_or_404(Product, product_id)
    qty = parse_quantity(request.form.get("quantity"))
    if qty is None:
        flash("Enter a quantity between 1 and 99 (use Remove to delete an item).", "error")
    elif qty > product.stock:
        flash(f"Only {product.stock} of {product.name} in stock.", "error")
    else:
        cart[str(product_id)] = qty
        save_cart(cart)
        flash("Cart updated.", "success")
    return redirect(url_for("shop.cart"))


@shop_bp.route("/cart/remove/<int:product_id>", methods=["POST"])
def cart_remove(product_id):
    cart = get_cart()
    if cart.pop(str(product_id), None) is not None:
        save_cart(cart)
        flash("Item removed from your cart.", "success")
    return redirect(url_for("shop.cart"))


# ---------- checkout ----------
def _checkout_page(lines, subtotal, delivery, total, form, errors):
    session["checkout_token"] = uuid4().hex
    return render_template("checkout.html", lines=lines, subtotal=subtotal, delivery=delivery,
                           total=total, form=form, errors=errors, token=session["checkout_token"])


@shop_bp.route("/checkout", methods=["GET", "POST"])
def checkout():
    cart = get_cart()
    if not cart:
        flash("Your cart is empty.", "info")
        return redirect(url_for("shop.equipment"))
    lines, subtotal, delivery, total = cart_lines(cart)
    if not lines:
        save_cart({})
        flash("The products in your cart are no longer available.", "error")
        return redirect(url_for("shop.equipment"))
    if request.method == "GET":
        return _checkout_page(lines, subtotal, delivery, total, {}, {})

    token = request.form.get("checkout_token", "")
    expected = session.pop("checkout_token", None)
    clean, errors = validate_checkout(request.form)
    if not expected or token != expected:
        flash("This checkout form has expired. Please review it and submit again.", "error")
        return _checkout_page(lines, subtotal, delivery, total, request.form, errors)
    if errors:
        flash("Please fix the highlighted fields.", "error")
        return _checkout_page(lines, subtotal, delivery, total, request.form, errors)

    try:
        order = place_order(clean, cart, token)
    except DuplicateOrderError as dup:
        flash("This order was already placed.", "info")
        return redirect(url_for("shop.order_detail", order_number=dup.order_number))
    except OrderError as exc:
        flash(str(exc), "error")
        return redirect(url_for("shop.cart"))

    save_cart({})
    _remember_order(order)
    flash("Order placed successfully!", "success")
    return redirect(url_for("shop.order_detail", order_number=order.order_number))


# ---------- orders ----------
@shop_bp.route("/orders", methods=["GET", "POST"])
def orders():
    if request.method == "POST":
        number = request.form.get("order_number", "").strip().upper()
        contact = "".join(ch for ch in request.form.get("contact", "") if ch.isdigit())[-10:]
        order = Order.query.filter_by(order_number=number).first()
        if order and contact and order.contact == contact:
            _remember_order(order)
            return redirect(url_for("shop.order_detail", order_number=order.order_number))
        flash("No order matches that order number and contact number.", "error")
        return redirect(url_for("shop.orders"))
    ids = session.get("my_orders", [])
    my_orders = (Order.query.filter(Order.id.in_(ids)).order_by(Order.created_at.desc()).all()
                 if ids else [])
    return render_template("order_history.html", orders=my_orders, admin_view=False)


@shop_bp.route("/orders/<order_number>")
def order_detail(order_number):
    order = Order.query.filter_by(order_number=order_number).first_or_404()
    if order.id not in session.get("my_orders", []) and not session.get("admin_id"):
        flash("Look up your order with its order number and contact number.", "info")
        return redirect(url_for("shop.orders"))
    return render_template("order_confirmation.html", order=order)

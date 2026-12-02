"""Administrator area: login, product management, order list."""
from functools import wraps

from flask import (Blueprint, current_app, flash, redirect, render_template, request, session,
                   url_for)
from sqlalchemy import func
from sqlalchemy.exc import IntegrityError, SQLAlchemyError
from werkzeug.security import check_password_hash, generate_password_hash

from extensions import db
from models import AdminUser, Order, OrderItem, Player, Product
from utils import format_inr
from validators import available_image_files, parse_int, validate_product

admin_bp = Blueprint("admin", __name__, url_prefix="/admin")

# Used so a wrong username takes about as long as a wrong password.
_DUMMY_HASH = generate_password_hash("not-a-real-password", method="pbkdf2:sha256")


def admin_required(view):
    @wraps(view)
    def wrapper(*args, **kwargs):
        admin = db.session.get(AdminUser, session["admin_id"]) if session.get("admin_id") else None
        if admin is None:
            session.pop("admin_id", None)
            flash("Please log in as an administrator.", "info")
            return redirect(url_for("admin.login", next=request.path))
        return view(*args, **kwargs)
    return wrapper


def _safe_next(target):
    return target if target and target.startswith("/") and not target.startswith("//") else None


@admin_bp.route("/login", methods=["GET", "POST"])
def login():
    if request.method == "POST":
        username = request.form.get("username", "").strip()
        password = request.form.get("password", "")
        admin = AdminUser.query.filter_by(username=username).first()
        if admin and admin.check_password(password):
            session["admin_id"] = admin.id
            flash("Logged in.", "success")
            return redirect(_safe_next(request.args.get("next")) or url_for("admin.dashboard"))
        if admin is None:
            check_password_hash(_DUMMY_HASH, password)
        flash("Invalid username or password.", "error")
    return render_template("admin_login.html")


@admin_bp.route("/logout", methods=["POST"])
def logout():
    session.pop("admin_id", None)
    flash("Logged out.", "success")
    return redirect(url_for("index"))


@admin_bp.route("")
@admin_required
def dashboard():
    threshold = current_app.config["LOW_STOCK_THRESHOLD"]
    low_stock = Product.query.filter(Product.stock <= threshold).order_by(Product.stock).all()
    recent = Order.query.order_by(Order.created_at.desc()).limit(8).all()
    revenue = db.session.query(func.coalesce(func.sum(Order.total_paise), 0)).scalar()
    return render_template("admin_dashboard.html", low_stock=low_stock, recent=recent,
                           player_count=Player.query.count(), product_count=Product.query.count(),
                           order_count=Order.query.count(), revenue=format_inr(revenue),
                           threshold=threshold)


@admin_bp.route("/products")
@admin_required
def products():
    items = Product.query.order_by(Product.name).all()
    return render_template("admin_products.html", products=items,
                           threshold=current_app.config["LOW_STOCK_THRESHOLD"])


def _product_form(title, form, errors, product=None):
    return render_template("admin_product_form.html", title=title, form=form, errors=errors,
                           product=product,
                           images=available_image_files(current_app.static_folder))


@admin_bp.route("/products/new", methods=["GET", "POST"])
@admin_required
def product_new():
    if request.method == "GET":
        return _product_form("Add product", {"image": "placeholder.svg"}, {})
    images = available_image_files(current_app.static_folder)
    clean, errors = validate_product(request.form, images)
    if errors:
        flash("Please fix the highlighted fields.", "error")
        return _product_form("Add product", request.form, errors)
    try:
        db.session.add(Product(**clean))
        db.session.commit()
    except IntegrityError:
        db.session.rollback()
        return _product_form("Add product", request.form,
                             {"name": "A product with this name already exists."})
    except SQLAlchemyError:
        db.session.rollback()
        current_app.logger.exception("Product create failed")
        flash("A database error occurred. The product was not saved.", "error")
        return _product_form("Add product", request.form, {})
    flash(f"Product '{clean['name']}' added.", "success")
    return redirect(url_for("admin.products"))


@admin_bp.route("/products/<int:product_id>/edit", methods=["GET", "POST"])
@admin_required
def product_edit(product_id):
    product = db.get_or_404(Product, product_id)
    if request.method == "GET":
        form = {"name": product.name, "category": product.category,
                "description": product.description, "price": f"{product.price_paise / 100:.2f}",
                "stock": product.stock, "image": product.image}
        return _product_form("Edit product", form, {}, product)
    images = available_image_files(current_app.static_folder)
    clean, errors = validate_product(request.form, images, existing_id=product.id)
    if errors:
        flash("Please fix the highlighted fields.", "error")
        return _product_form("Edit product", request.form, errors, product)
    try:
        for field, value in clean.items():
            setattr(product, field, value)
        db.session.commit()
    except IntegrityError:
        db.session.rollback()
        return _product_form("Edit product", request.form,
                             {"name": "A product with this name already exists."}, product)
    except SQLAlchemyError:
        db.session.rollback()
        current_app.logger.exception("Product update failed")
        flash("A database error occurred. Changes were not saved.", "error")
        return _product_form("Edit product", request.form, {}, product)
    flash("Product updated.", "success")
    return redirect(url_for("admin.products"))


@admin_bp.route("/products/<int:product_id>/stock", methods=["POST"])
@admin_required
def product_stock(product_id):
    product = db.get_or_404(Product, product_id)
    stock = parse_int(request.form.get("stock"))
    if stock is None or stock > 100000:
        flash("Stock must be a whole number between 0 and 100000.", "error")
    else:
        try:
            product.stock = stock
            db.session.commit()
            flash(f"Stock for {product.name} set to {stock}.", "success")
        except SQLAlchemyError:
            db.session.rollback()
            flash("A database error occurred. Stock was not changed.", "error")
    return redirect(url_for("admin.products"))


@admin_bp.route("/products/<int:product_id>/delete", methods=["POST"])
@admin_required
def product_delete(product_id):
    product = db.get_or_404(Product, product_id)
    if OrderItem.query.filter_by(product_id=product.id).first():
        flash(f"{product.name} appears in past orders and cannot be deleted. "
              "Set its stock to 0 instead.", "error")
        return redirect(url_for("admin.products"))
    try:
        db.session.delete(product)
        db.session.commit()
    except SQLAlchemyError:
        db.session.rollback()
        current_app.logger.exception("Product delete failed")
        flash("A database error occurred. The product was not deleted.", "error")
        return redirect(url_for("admin.products"))
    flash(f"Product '{product.name}' deleted.", "success")
    return redirect(url_for("admin.products"))


@admin_bp.route("/orders")
@admin_required
def orders():
    all_orders = Order.query.order_by(Order.created_at.desc()).all()
    return render_template("order_history.html", orders=all_orders, admin_view=True)

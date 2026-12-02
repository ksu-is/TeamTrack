"""Database models. All money values are integer paise (no floating point)."""
import sqlite3
from datetime import date, datetime

from sqlalchemy import CheckConstraint, event
from sqlalchemy.engine import Engine
from werkzeug.security import check_password_hash, generate_password_hash

from extensions import db
from utils import format_inr


@event.listens_for(Engine, "connect")
def enable_sqlite_foreign_keys(dbapi_connection, connection_record):
    """SQLite ignores foreign keys unless this is switched on for every connection."""
    if isinstance(dbapi_connection, sqlite3.Connection):
        cursor = dbapi_connection.cursor()
        cursor.execute("PRAGMA foreign_keys=ON")
        cursor.close()


class Player(db.Model):
    __tablename__ = "players"
    __table_args__ = (
        CheckConstraint("age >= 5 AND age <= 100", name="ck_players_age"),
        {"sqlite_autoincrement": True},  # ids are never reused after deletion
    )

    id = db.Column(db.Integer, primary_key=True)
    player_code = db.Column(db.String(20), unique=True, nullable=False)  # e.g. PLY-0001
    full_name = db.Column(db.String(100), nullable=False)
    age = db.Column(db.Integer, nullable=False)
    gender = db.Column(db.String(20), nullable=False)
    contact = db.Column(db.String(15), nullable=False)
    email = db.Column(db.String(120), unique=True, nullable=False)
    sport = db.Column(db.String(50), nullable=False)
    registration_date = db.Column(db.Date, nullable=False, default=date.today)


class Product(db.Model):
    __tablename__ = "products"
    __table_args__ = (
        CheckConstraint("price_paise >= 0", name="ck_products_price"),
        CheckConstraint("stock >= 0", name="ck_products_stock"),
    )

    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(100), unique=True, nullable=False)
    category = db.Column(db.String(50), nullable=False)
    description = db.Column(db.Text, nullable=False, default="")
    price_paise = db.Column(db.Integer, nullable=False)
    stock = db.Column(db.Integer, nullable=False, default=0)
    image = db.Column(db.String(120), nullable=False, default="placeholder.svg")

    @property
    def price_display(self):
        return format_inr(self.price_paise)


class Order(db.Model):
    __tablename__ = "orders"
    __table_args__ = (
        CheckConstraint("subtotal_paise >= 0 AND delivery_paise >= 0 AND total_paise >= 0",
                        name="ck_orders_money"),
    )

    id = db.Column(db.Integer, primary_key=True)
    order_number = db.Column(db.String(30), unique=True, nullable=False)
    # One-time token from the checkout form; the UNIQUE constraint blocks duplicate submissions.
    submission_token = db.Column(db.String(64), unique=True, nullable=True)
    customer_name = db.Column(db.String(100), nullable=False)
    contact = db.Column(db.String(15), nullable=False)
    address = db.Column(db.Text, nullable=False)
    subtotal_paise = db.Column(db.Integer, nullable=False)
    delivery_paise = db.Column(db.Integer, nullable=False)
    total_paise = db.Column(db.Integer, nullable=False)
    created_at = db.Column(db.DateTime, nullable=False, default=datetime.now)

    items = db.relationship("OrderItem", backref="order", cascade="all, delete-orphan",
                            order_by="OrderItem.id")


class OrderItem(db.Model):
    __tablename__ = "order_items"
    __table_args__ = (
        CheckConstraint("quantity > 0", name="ck_order_items_qty"),
        CheckConstraint("unit_price_paise >= 0 AND line_total_paise >= 0", name="ck_order_items_money"),
    )

    id = db.Column(db.Integer, primary_key=True)
    order_id = db.Column(db.Integer, db.ForeignKey("orders.id"), nullable=False)
    product_id = db.Column(db.Integer, db.ForeignKey("products.id"), nullable=False)
    product_name = db.Column(db.String(100), nullable=False)       # snapshot at purchase time
    unit_price_paise = db.Column(db.Integer, nullable=False)       # snapshot at purchase time
    quantity = db.Column(db.Integer, nullable=False)
    line_total_paise = db.Column(db.Integer, nullable=False)

    product = db.relationship("Product")


class AdminUser(db.Model):
    __tablename__ = "admin_users"

    id = db.Column(db.Integer, primary_key=True)
    username = db.Column(db.String(50), unique=True, nullable=False)
    password_hash = db.Column(db.String(255), nullable=False)

    def set_password(self, password):
        self.password_hash = generate_password_hash(password, method="pbkdf2:sha256")

    def check_password(self, password):
        return check_password_hash(self.password_hash, password)

"""Sports Management System - application factory and command-line tools.

Run with:   flask --app app run --debug
"""
import click
from flask import Flask, flash, redirect, render_template, session, url_for
from flask_wtf.csrf import CSRFError

from config import Config
from extensions import csrf, db
from models import AdminUser, Order, Player, Product
from utils import format_inr


def create_app(test_config=None):
    app = Flask(__name__)
    app.config.from_object(Config)
    if test_config:
        app.config.update(test_config)

    db.init_app(app)
    csrf.init_app(app)

    from routes_admin import admin_bp
    from routes_players import players_bp
    from routes_shop import shop_bp
    app.register_blueprint(players_bp)
    app.register_blueprint(shop_bp)
    app.register_blueprint(admin_bp)

    app.jinja_env.filters["inr"] = format_inr

    @app.context_processor
    def inject_globals():
        cart = session.get("cart", {})
        return {"cart_count": sum(q for q in cart.values() if isinstance(q, int)),
                "is_admin": bool(session.get("admin_id"))}

    @app.route("/")
    def index():
        threshold = app.config["LOW_STOCK_THRESHOLD"]
        low_stock = Product.query.filter(Product.stock <= threshold).order_by(Product.stock).all()
        recent = Order.query.order_by(Order.created_at.desc()).limit(5).all()
        return render_template("index.html", player_count=Player.query.count(),
                               product_count=Product.query.count(), low_stock=low_stock,
                               recent=recent, threshold=threshold)

    @app.errorhandler(404)
    def not_found(error):
        return render_template("error.html", code=404, message="We could not find that page."), 404

    @app.errorhandler(CSRFError)
    def csrf_error(error):
        flash("Your form session expired. Please try again.", "error")
        return render_template("error.html", code=400,
                               message="The form could not be verified (CSRF check failed). "
                                       "Go back, refresh the page and try again."), 400

    @app.errorhandler(500)
    def server_error(error):
        db.session.rollback()
        return render_template("error.html", code=500,
                               message="Something went wrong on our side. Please try again."), 500

    # Create the tables automatically (safe to run repeatedly).
    with app.app_context():
        db.create_all()
        # First real run: fill an empty catalogue with the sample products.
        if not app.config.get("TESTING") and Product.query.count() == 0:
            from seed import seed_products
            seed_products()

    register_commands(app)
    return app


def register_commands(app):
    @app.cli.command("init-db")
    def init_db():
        """Create all database tables (does nothing if they exist)."""
        db.create_all()
        click.echo("Database initialised.")

    @app.cli.command("seed")
    def seed():
        """Add sample products (safe to run many times)."""
        from seed import seed_products
        added = seed_products()
        click.echo(f"Seed complete: {added} new product(s) added.")

    @app.cli.command("create-admin")
    @click.option("--username", prompt=True, help="Administrator username")
    @click.password_option(help="Administrator password (min 8 characters)")
    def create_admin(username, password):
        """Create the first administrator account (password is hashed, never stored)."""
        username = username.strip()
        if not 3 <= len(username) <= 50:
            raise click.ClickException("Username must be 3-50 characters.")
        if len(password) < 8:
            raise click.ClickException("Password must be at least 8 characters.")
        if AdminUser.query.filter_by(username=username).first():
            raise click.ClickException("That username already exists.")
        admin = AdminUser(username=username)
        admin.set_password(password)
        db.session.add(admin)
        db.session.commit()
        click.echo(f"Administrator '{username}' created.")


if __name__ == "__main__":
    create_app().run(debug=True)

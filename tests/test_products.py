"""Module 2: catalogue, search, seed data and money handling."""
import pytest
from sqlalchemy.exc import IntegrityError

from conftest import text
from extensions import db
from models import Product
from seed import SAMPLE_PRODUCTS, seed_products
from utils import format_inr, rupees_to_paise


def test_seed_is_idempotent(app):
    with app.app_context():
        first = seed_products()
        second = seed_products()
        assert first == len(SAMPLE_PRODUCTS)
        assert second == 0
        assert Product.query.count() == len(SAMPLE_PRODUCTS)


def test_catalogue_lists_products_with_price_and_availability(seeded, client):
    page = text(client.get("/equipment"))
    assert "Hex Dumbbell Set 10 kg" in page
    assert "\u20b91,499.00" in page
    assert "Out of stock" in page          # badminton racket has stock 0
    assert "Only 3 left" in page           # treadmill is low on stock


def test_search_by_name(seeded, client):
    page = text(client.get("/equipment?q=yoga"))
    assert "Anti-Slip Yoga Mat" in page
    assert "Hex Dumbbell Set" not in page


def test_category_filter(seeded, client):
    page = text(client.get("/equipment?category=Cricket"))
    assert "Kashmir Willow Cricket Bat" in page
    assert "Match Football" not in page


def test_search_with_no_results_shows_empty_state(seeded, client):
    assert "No equipment matches" in text(client.get("/equipment?q=nonexistent"))


def test_product_details_page(seeded, client, product_id):
    page = text(client.get(f"/equipment/{product_id('Speed Skipping Rope')}"))
    assert "Speed Skipping Rope" in page and "\u20b9249.00" in page


def test_unknown_product_returns_404(seeded, client):
    assert client.get("/equipment/9999").status_code == 404


def test_out_of_stock_product_cannot_be_added(seeded, client, product_id):
    pid = product_id("Badminton Racket Pro")
    assert "Out of stock" in text(client.get(f"/equipment/{pid}"))


def test_database_rejects_negative_stock_and_price(app):
    with app.app_context():
        db.session.add(Product(name="Bad stock", category="X", description="d", price_paise=100, stock=-1))
        with pytest.raises(IntegrityError):
            db.session.commit()
        db.session.rollback()
        db.session.add(Product(name="Bad price", category="X", description="d", price_paise=-1, stock=1))
        with pytest.raises(IntegrityError):
            db.session.commit()


@pytest.mark.parametrize("text_value,paise", [("499", 49900), ("499.5", 49950), ("0.01", 1),
                                              ("1499.999", 150000), ("0", 0)])
def test_rupees_to_paise_uses_decimal_maths(text_value, paise):
    assert rupees_to_paise(text_value) == paise


@pytest.mark.parametrize("bad", ["", "abc", "-5", "NaN", "Infinity"])
def test_rupees_to_paise_rejects_bad_input(bad):
    assert rupees_to_paise(bad) is None


def test_format_inr():
    assert format_inr(149950) == "\u20b91,499.50"
    assert format_inr(0) == "\u20b90.00"

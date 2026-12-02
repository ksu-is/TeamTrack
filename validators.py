"""Server-side validation. Each function returns (clean_data, errors).

`errors` is a dict {field_name: message}. An empty dict means the data is valid.
"""
import os
import re
from datetime import date, datetime

from sqlalchemy import func

from models import Player, Product
from utils import rupees_to_paise

SPORTS = ["Cricket", "Football", "Basketball", "Badminton", "Tennis", "Athletics",
          "Swimming", "Hockey", "Kabaddi", "Volleyball", "Table Tennis", "Yoga",
          "Gym & Fitness"]
GENDERS = ["Male", "Female", "Other"]
MIN_AGE, MAX_AGE = 5, 100

EMAIL_RE = re.compile(r"^[A-Za-z0-9._%+\-]+@[A-Za-z0-9\-]+(\.[A-Za-z0-9\-]+)*\.[A-Za-z]{2,}$")
NAME_RE = re.compile(r"^[A-Za-z][A-Za-z .'\-]{1,99}$")


def normalize_phone(raw):
    """Accept Indian mobile numbers (optionally with +91 / 0 prefix). Returns 10 digits or None."""
    cleaned = re.sub(r"[\s\-()]", "", raw or "")
    if cleaned.startswith("+91"):
        cleaned = cleaned[3:]
    elif cleaned.startswith("91") and len(cleaned) == 12:
        cleaned = cleaned[2:]
    elif cleaned.startswith("0") and len(cleaned) == 11:
        cleaned = cleaned[1:]
    return cleaned if re.fullmatch(r"[6-9]\d{9}", cleaned) else None


def parse_int(raw):
    """Strict integer parsing: digits only (no decimals, no signs, no blanks)."""
    raw = (raw or "").strip()
    return int(raw) if re.fullmatch(r"\d{1,9}", raw) else None


def validate_player(form, existing_id=None):
    errors, clean = {}, {}

    name = " ".join((form.get("full_name") or "").split())
    if not name:
        errors["full_name"] = "Full name is required."
    elif not NAME_RE.match(name):
        errors["full_name"] = "Name must be 2-100 characters: letters, spaces, . ' - only."
    clean["full_name"] = name

    age_raw = (form.get("age") or "").strip()
    age = parse_int(age_raw)
    if not age_raw:
        errors["age"] = "Age is required."
    elif age is None:
        errors["age"] = "Age must be a whole number."
    elif not MIN_AGE <= age <= MAX_AGE:
        errors["age"] = f"Age must be between {MIN_AGE} and {MAX_AGE}."
    clean["age"] = age

    gender = (form.get("gender") or "").strip()
    if not gender:
        errors["gender"] = "Gender is required."
    elif gender not in GENDERS:
        errors["gender"] = "Choose a gender from the list."
    clean["gender"] = gender

    contact_raw = (form.get("contact") or "").strip()
    contact = normalize_phone(contact_raw)
    if not contact_raw:
        errors["contact"] = "Contact number is required."
    elif contact is None:
        errors["contact"] = "Enter a valid 10-digit mobile number starting with 6-9."
    clean["contact"] = contact or contact_raw

    email = (form.get("email") or "").strip().lower()
    if not email:
        errors["email"] = "Email is required."
    elif len(email) > 120 or not EMAIL_RE.match(email):
        errors["email"] = "Enter a valid email address (e.g. name@example.com)."
    else:
        query = Player.query.filter(func.lower(Player.email) == email)
        if existing_id is not None:
            query = query.filter(Player.id != existing_id)
        if query.first():
            errors["email"] = "This email address is already registered."
    clean["email"] = email

    sport = (form.get("sport") or "").strip()
    if not sport:
        errors["sport"] = "Sport is required."
    elif sport not in SPORTS:
        errors["sport"] = "Choose a sport from the list."
    clean["sport"] = sport

    date_raw = (form.get("registration_date") or "").strip()
    if not date_raw:
        clean["registration_date"] = date.today()
    else:
        try:
            parsed = datetime.strptime(date_raw, "%Y-%m-%d").date()
            if parsed > date.today():
                errors["registration_date"] = "Registration date cannot be in the future."
            clean["registration_date"] = parsed
        except ValueError:
            errors["registration_date"] = "Enter a valid date (YYYY-MM-DD)."
            clean["registration_date"] = date.today()

    return clean, errors


def validate_checkout(form):
    errors, clean = {}, {}

    name = " ".join((form.get("customer_name") or "").split())
    if not name:
        errors["customer_name"] = "Customer name is required."
    elif not NAME_RE.match(name):
        errors["customer_name"] = "Name must be 2-100 characters: letters, spaces, . ' - only."
    clean["customer_name"] = name

    contact_raw = (form.get("contact") or "").strip()
    contact = normalize_phone(contact_raw)
    if not contact_raw:
        errors["contact"] = "Contact number is required."
    elif contact is None:
        errors["contact"] = "Enter a valid 10-digit mobile number starting with 6-9."
    clean["contact"] = contact or contact_raw

    address = (form.get("address") or "").strip()
    if not address:
        errors["address"] = "Delivery address is required."
    elif not 10 <= len(address) <= 300:
        errors["address"] = "Address must be between 10 and 300 characters."
    clean["address"] = address

    return clean, errors


def validate_product(form, available_images, existing_id=None):
    errors, clean = {}, {}

    name = " ".join((form.get("name") or "").split())
    if not 2 <= len(name) <= 100:
        errors["name"] = "Product name must be 2-100 characters."
    else:
        query = Product.query.filter(func.lower(Product.name) == name.lower())
        if existing_id is not None:
            query = query.filter(Product.id != existing_id)
        if query.first():
            errors["name"] = "A product with this name already exists."
    clean["name"] = name

    category = " ".join((form.get("category") or "").split())
    if not 2 <= len(category) <= 50:
        errors["category"] = "Category must be 2-50 characters."
    clean["category"] = category

    description = (form.get("description") or "").strip()
    if not 10 <= len(description) <= 500:
        errors["description"] = "Description must be 10-500 characters."
    clean["description"] = description

    price_raw = (form.get("price") or "").strip()
    price = rupees_to_paise(price_raw)
    if not price_raw:
        errors["price"] = "Price is required."
    elif price is None:
        errors["price"] = "Enter a valid price in rupees, e.g. 499 or 499.50."
    elif price <= 0:
        errors["price"] = "Price must be greater than zero."
    elif price > 10_000_000:
        errors["price"] = "Price cannot exceed 10,00,000."
    clean["price_paise"] = price

    stock_raw = (form.get("stock") or "").strip()
    stock = parse_int(stock_raw)
    if not stock_raw:
        errors["stock"] = "Stock quantity is required."
    elif stock is None:
        errors["stock"] = "Stock must be a whole number (0 or more)."
    elif stock > 100000:
        errors["stock"] = "Stock cannot exceed 100,000 units.."
    clean["stock"] = stock

    image = (form.get("image") or "placeholder.svg").strip()
    if image not in available_images:
        errors["image"] = "Choose an image from the list."
    clean["image"] = image

    return clean, errors


def available_image_files(static_folder):
    folder = os.path.join(static_folder, "images")
    if not os.path.isdir(folder):
        return ["placeholder.svg"]
    return sorted(f for f in os.listdir(folder)
                  if f.lower().endswith((".svg", ".png", ".jpg", ".jpeg", ".webp")))

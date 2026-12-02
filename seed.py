"""Idempotent sample data. Run: python seed.py   (or: flask --app app seed)"""
from extensions import db
from models import Product

SAMPLE_PRODUCTS = [
    # name, category, description, price in paise, stock, image
    ("Hex Dumbbell Set 10 kg", "Gym", "Rubber-coated hex dumbbells, 2 x 5 kg, anti-roll design for home workouts.", 149900, 25, "dumbbells.svg"),
    ("Motorised Treadmill T200", "Gym", "Foldable treadmill with 12 speed levels, LCD display and 100 kg max user weight.", 2499900, 3, "treadmill.svg"),
    ("Kettlebell 12 kg", "Gym", "Cast iron kettlebell with a wide handle and flat base for swings and squats.", 129900, 14, "kettlebell.svg"),
    ("Anti-Slip Yoga Mat 6 mm", "Yoga", "Cushioned 6 mm yoga mat with a non-slip surface and carry strap.", 59900, 40, "yoga-mat.svg"),
    ("Kashmir Willow Cricket Bat", "Cricket", "Full-size Kashmir willow bat with a cane handle, ready to play.", 249900, 9, "cricket-bat.svg"),
    ("Match Football Size 5", "Football", "Machine-stitched size 5 football for turf and grass, durable PU cover.", 79900, 30, "football.svg"),
    ("Speed Skipping Rope", "Fitness", "Adjustable speed rope with ball bearings and foam grips.", 24900, 4, "skipping-rope.svg"),
    ("Resistance Band Set (5 pcs)", "Fitness", "Five latex loop bands in different resistance levels with a carry pouch.", 49900, 35, "resistance-bands.svg"),
    ("Badminton Racket Pro", "Badminton", "Lightweight graphite-aluminium racket pre-strung with a padded cover.", 89900, 0, "badminton-racket.svg"),
    ("Sports Water Bottle 1 L", "Accessories", "BPA-free 1 litre bottle with a leak-proof flip cap.", 34900, 50, "bottle.svg"),
    ("Basketball Size 7", "Basketball", "Indoor and outdoor rubber basketball with deep channels for grip.", 119900, 22, "basketball.svg"),
    ("Volleyball Match Ball", "Volleyball", "Soft-touch synthetic leather volleyball for training and club matches.", 89900, 18, "volleyball.svg"),
    ("Graphite Tennis Racket", "Tennis", "Lightweight graphite frame, pre-strung, comes with a protective cover.", 179900, 11, "tennis-racket.svg"),
    ("Tennis Balls (Pack of 3)", "Tennis", "Pressurised felt tennis balls for hard and clay courts.", 39900, 60, "tennis-balls.svg"),
    ("Leather Cricket Ball (Red)", "Cricket", "Four-piece hand-stitched leather cricket ball for match play.", 29900, 45, "cricket-ball.svg"),
    ("Cricket Batting Gloves", "Cricket", "Padded cotton and PU batting gloves with flexible finger protection.", 79900, 16, "gloves.svg"),
    ("Pro Boxing Gloves 14 oz", "Boxing", "Multi-layer foam boxing gloves with a secure wrist strap.", 139900, 13, "gloves.svg"),
    ("Filled Punching Bag 4 ft", "Boxing", "Heavy-duty 4 ft punching bag, pre-filled, with hanging chains.", 349900, 6, "punching-bag.svg"),
    ("Olympic Barbell Rod 7 ft", "Gym", "Chrome-finish 7 ft barbell rod with knurled grip, 200 kg capacity.", 599900, 5, "barbell.svg"),
    ("Cast Iron Weight Plates 20 kg", "Gym", "Set of four 5 kg cast iron plates with a 28 mm centre hole.", 249900, 12, "weight-plates.svg"),
    ("Spin Exercise Bike", "Gym", "Belt-drive indoor cycle with adjustable seat, resistance knob and flywheel.", 1899900, 2, "exercise-bike.svg"),
    ("High-Density Foam Roller 33 cm", "Yoga", "Textured foam roller for muscle recovery and stretching routines.", 69900, 27, "foam-roller.svg"),
    ("Feather Shuttlecocks (Pack of 12)", "Badminton", "Goose-feather shuttlecocks with a cork base, tournament speed 77.", 59900, 40, "shuttlecock.svg"),
    ("Table Tennis Bat Set", "Table Tennis", "Two rubber-faced bats and three balls in a zip carry case.", 69900, 20, "tt-bat.svg"),
    ("Adjustable Dumbbell Pair 20 kg", "Gym", "Pair of adjustable dumbbells with locking collars and spare plates.", 349900, 8, "dumbbells.svg"),
]


def seed_products():
    """Insert each product only if its name does not exist yet. Returns number added."""
    added = 0
    for name, category, description, price, stock, image in SAMPLE_PRODUCTS:
        if Product.query.filter_by(name=name).first() is None:
            db.session.add(Product(name=name, category=category, description=description,
                                   price_paise=price, stock=stock, image=image))
            added += 1
    db.session.commit()
    return added


if __name__ == "__main__":
    from app import create_app
    with create_app().app_context():
        count = seed_products()
        print(f"Seed complete: {count} new product(s) added.")

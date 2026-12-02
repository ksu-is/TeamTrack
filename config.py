"""Application configuration.

Secrets are read from environment variables. If SECRET_KEY is not set, a random
key is generated for this run only (fine for development; sessions reset when
the server restarts). Set SECRET_KEY permanently for anything beyond development.
"""
import os
import secrets


class Config:
    SECRET_KEY = os.environ.get("SECRET_KEY") or secrets.token_hex(32)
    # Relative SQLite paths are stored inside the "instance" folder.
    SQLALCHEMY_DATABASE_URI = os.environ.get("DATABASE_URL") or "sqlite:///sports.db"
    SQLALCHEMY_TRACK_MODIFICATIONS = False

    SESSION_COOKIE_HTTPONLY = True
    SESSION_COOKIE_SAMESITE = "Lax"

    # Shop rules (all money is stored as integer paise: 100 paise = Rs 1)
    LOW_STOCK_THRESHOLD = 5
    MAX_QTY_PER_ITEM = 99
    DELIVERY_FEE_PAISE = 9900                 # Rs 99
    FREE_DELIVERY_THRESHOLD_PAISE = 200000    # free delivery from Rs 2000

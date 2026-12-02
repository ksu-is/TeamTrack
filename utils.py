"""Small helpers for money handling (Decimal in, integer paise out)."""
from decimal import ROUND_HALF_UP, Decimal, InvalidOperation


def rupees_to_paise(text):
    """Convert text like '1499.50' to 149950 paise. Returns None if invalid."""
    try:
        value = Decimal(str(text).strip())
    except (InvalidOperation, ValueError):
        return None
    if not value.is_finite() or value < 0:
        return None
    value = value.quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)
    return int(value * 100)


def format_inr(paise):
    """149950 -> '₹1,499.50' (integer maths only)."""
    paise = int(paise or 0)
    rupees, rest = divmod(paise, 100)
    return f"\u20b9{rupees:,}.{rest:02d}"

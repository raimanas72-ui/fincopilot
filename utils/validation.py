"""Input validation shared by uploads, edits, and agent calls."""
from datetime import date
from decimal import Decimal, InvalidOperation
import re
from utils.upload_safety import MAX_FIELD_CHARS

TYPES = {"sale", "purchase", "expense", "customer_payment", "supplier_payment"}
MODES = {"cash", "upi", "bank", "credit"}
STATUSES = {"paid", "unpaid"}
REQUIRED = ["date", "type", "party", "item", "quantity", "amount", "payment_mode", "status"]


def validate_transaction(raw):
    """Return a clean record or raise ValueError with a useful field message."""
    try:
        text=str(raw.get("date", "")).strip()
        if not re.fullmatch(r'\d{4}-\d{2}-\d{2}',text):raise ValueError('invalid format')
        when = date.fromisoformat(text)
    except ValueError as exc:
        raise ValueError("date must be YYYY-MM-DD") from exc
    kind = str(raw.get("type", "")).strip().lower()
    mode = str(raw.get("payment_mode", "")).strip().lower()
    status = str(raw.get("status", "")).strip().lower()
    party = str(raw.get("party", "")).strip()
    item = str(raw.get("item", "")).strip()
    if len(party)>MAX_FIELD_CHARS or len(item)>MAX_FIELD_CHARS:
        raise ValueError('A field exceeds 256 characters.')
    if kind not in TYPES:
        raise ValueError("invalid transaction type")
    if mode not in MODES:
        raise ValueError("invalid payment mode")
    if status not in STATUSES:
        raise ValueError("status must be paid or unpaid")
    if not party or party.lower() == "nan":
        raise ValueError("party is required")
    if kind in {"customer_payment", "supplier_payment"} and mode == "credit":
        raise ValueError("payments need an actual cash, UPI, or bank mode")
    if mode == "credit" and status != "unpaid":
        raise ValueError("credit transactions must be unpaid")
    if mode != "credit" and status != "paid":
        raise ValueError("non-credit transactions must be paid")
    try:
        amount_text=str(raw.get("amount", "")).strip()
        if not re.fullmatch(r'\d+(?:\.\d{1,2})?',amount_text):raise ValueError('amount must be a number with at most two decimal places')
        amount = Decimal(amount_text)
        quantity = Decimal(str(raw.get("quantity", 1) or 1))
    except InvalidOperation as exc:
        raise ValueError("amount and quantity must be numbers") from exc
    if not amount.is_finite() or amount <= 0 or not quantity.is_finite() or quantity <= 0:
        raise ValueError("amount and quantity must be positive finite numbers")
    if amount>Decimal('1000000000000') or quantity>Decimal('1000000000'):
        raise ValueError('amount or quantity is too large')
    return dict(date=when.isoformat(), type=kind, party=party, item=item,
                quantity=float(quantity), amount=round(float(amount), 2),
                payment_mode=mode, status=status)

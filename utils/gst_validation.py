
"""Basic GST input checks. These do not establish tax eligibility."""
import re
from datetime import date
from decimal import Decimal, InvalidOperation


def required_text(value, field):
    text = "" if value is None else str(value).strip()
    if not text or text.lower() in {"nan", "none", "null"}:
        raise ValueError(f"{field} is required")
    return text


def validate_gstin(value, field="GSTIN"):
    """Check structure only; not checksum or live registration status."""
    text = required_text(value, field).upper()
    pattern = r"[0-9]{2}[A-Z]{5}[0-9]{4}[A-Z][1-9A-Z]Z[0-9A-Z]"
    if not re.fullmatch(pattern, text):
        raise ValueError(f"{field} must have the 15-character GSTIN structure")
    return text


def validate_invoice_date(value, field="document_date"):
    text = required_text(value, field)
    if not re.fullmatch(r"\d{4}-\d{2}-\d{2}", text):
        raise ValueError(f"{field} must be YYYY-MM-DD")
    try:
        return date.fromisoformat(text).isoformat()
    except ValueError as exc:
        raise ValueError(f"{field} is not a valid calendar date") from exc


def amount_to_paise(value, field="amount"):
    """Accept plain rupee amounts; reject missing, negative or fractional paise."""
    text = required_text(value, field)
    if not re.fullmatch(r"\d+(?:\.\d{1,2})?", text):
        raise ValueError(
            f"{field} must be a non-negative number with at most "
            "two decimal places, without commas or currency symbols"
        )
    try:
        amount = Decimal(text)
    except InvalidOperation as exc:
        raise ValueError(f"{field} is not a valid amount") from exc
    if not amount.is_finite():
        raise ValueError(f"{field} must be finite")
    paise = int(amount * 100)
    if paise > 9223372036854775807:
        raise ValueError(f"{field} is too large to store")
    return paise


def rate_to_basis_points(value):
    """Convert an explicitly supplied percentage; does not validate tax treatment."""
    rate = amount_to_paise(value, "GST rate")
    if rate > 10000:
        raise ValueError("GST rate cannot exceed 100 percent")
    return rate


def validate_tax_line(raw):
    """Require explicit tax components; never infer a split from total tax."""
    fields = {
        "taxable_value": "taxable_value_paise",
        "cgst": "cgst_paise",
        "sgst_utgst": "sgst_utgst_paise",
        "igst": "igst_paise",
        "cess": "cess_paise",
    }
    clean = {
        output: amount_to_paise(raw.get(source), source)
        for source, output in fields.items()
    }
    if clean["igst_paise"] and (
        clean["cgst_paise"] or clean["sgst_utgst_paise"]
    ):
        raise ValueError(
            "This line contains both IGST and CGST/SGST. "
            "Review the source invoice before importing."
        )
    clean["gst_rate_basis_points"] = rate_to_basis_points(raw.get("gst_rate"))
    return clean

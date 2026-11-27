
"""Read-only preview for the FinCopilot GST CSV template."""
import csv
import io
import re
from decimal import Decimal
from utils.upload_safety import csv_rows

from utils.gst_validation import (
    required_text, validate_gstin, validate_invoice_date,
    amount_to_paise, validate_tax_line,
)

COLUMNS = [
    "direction", "document_type",
    "supplier_gstin", "recipient_gstin", "party_name",
    "document_number", "document_date",
    "original_document_number", "original_document_date",
    "place_of_supply", "reverse_charge", "invoice_total",
    "line_number", "description", "hsn_sac",
    "taxable_value", "gst_rate", "cgst", "sgst_utgst", "igst", "cess",
]


def preview_csv(data):
    errors = []
    groups = {}
    seen_lines = set()

    def error(row, message):
        errors.append({"row": row, "message": message})

    try:
        _, rows=csv_rows(data,COLUMNS)
        for row_number, raw in rows:
            try:
                if None in raw or any(value is None for value in raw.values()):
                    raise ValueError("Row has the wrong number of CSV fields")

                direction = required_text(raw["direction"], "direction").lower()
                if direction not in {"sale", "purchase"}:
                    raise ValueError("direction must be sale or purchase")

                kind = required_text(raw["document_type"], "document_type").lower()
                if kind != "invoice":
                    raise ValueError(
                        "This first importer supports invoices only. "
                        "Credit and debit notes need a separate review workflow."
                    )
                if raw["original_document_number"].strip() or raw["original_document_date"].strip():
                    raise ValueError(
                        "Original-document references require the amendment workflow"
                    )

                supplier = validate_gstin(raw["supplier_gstin"], "supplier_gstin")
                recipient_text = raw["recipient_gstin"].strip()
                recipient = (
                    validate_gstin(recipient_text, "recipient_gstin")
                    if recipient_text else None
                )
                if direction == "purchase" and recipient is None:
                    raise ValueError("recipient_gstin is required for a purchase")

                number = required_text(raw["document_number"], "document_number")
                when = validate_invoice_date(raw["document_date"])
                party = required_text(raw["party_name"], "party_name")
                place = required_text(raw["place_of_supply"], "place_of_supply")
                if len(place) != 2 or not place.isascii() or not place.isdigit():
                    raise ValueError("place_of_supply must be a two-digit code")

                reverse = raw["reverse_charge"].strip()
                if reverse not in {"0", "1"}:
                    raise ValueError("reverse_charge must be 0 or 1")

                if reverse == "1":
                    raise ValueError("Reverse-charge invoices require a separate review workflow")

                line_text = raw["line_number"].strip()
                if not line_text.isascii() or not line_text.isdigit() or int(line_text) < 1:
                    raise ValueError("line_number must be a positive integer")
                line_number = int(line_text)
                total = amount_to_paise(raw["invoice_total"], "invoice_total")
                if total == 0:
                    raise ValueError("invoice_total must be greater than zero")

                taxes = validate_tax_line(raw)
                description = required_text(raw["description"], "description")
                key = (direction, supplier, kind, number, when)
                line_key = key + (line_number,)
                if line_key in seen_lines:
                    raise ValueError("Duplicate invoice line in this upload")

                header = {
                    "direction": direction,
                    "document_type": kind,
                    "supplier_gstin": supplier,
                    "recipient_gstin": recipient,
                    "party_name": party,
                    "document_number": number,
                    "document_date": when,
                    "place_of_supply": place,
                    "reverse_charge": int(reverse),
                    "invoice_total_paise": total,
                }

                if key in groups and groups[key]["header"] != header:
                    raise ValueError(
                        "Lines of the same invoice contain conflicting header details"
                    )

                seen_lines.add(line_key)
                group = groups.setdefault(
                    key, {"header": header, "lines": [], "source_rows": []}
                )
                group["source_rows"].append(row_number)
                group["lines"].append({
                    "line_number": line_number,
                    "description": description,
                    "hsn_sac": raw["hsn_sac"].strip() or None,
                    **taxes,
                })

            except ValueError as exc:
                error(row_number, str(exc))

    except (ValueError, UnicodeError, csv.Error) as exc:
        message=str(exc);match=re.fullmatch(r'CSV row (\d+): (.*)',message)
        error(int(match.group(1)) if match else 1, match.group(2) if match else message)

    preview = []
    for group in groups.values():
        header = group["header"]
        calculated = sum(
            line["taxable_value_paise"] + line["cgst_paise"]
            + line["sgst_utgst_paise"] + line["igst_paise"]
            + line["cess_paise"]
            for line in group["lines"]
        )
        if calculated != header["invoice_total_paise"]:
            error(
                group["source_rows"][0],
                f"Invoice {header['document_number']}: line values and taxes "
                "do not equal the invoice total. Review missing lines, "
                "discounts, charges or rounding; do not silently adjust."
            )

        preview.append({
            "document_number": header["document_number"],
            "date": header["document_date"],
            "party": header["party_name"],
            "direction": header["direction"],
            "line_count": len(group["lines"]),
            "invoice_total": str(
                Decimal(header["invoice_total_paise"]) / Decimal(100)
            ),
            "source_rows": group["source_rows"],
        })

    if not groups and not errors:
        error(1, "CSV contains no invoice rows")

    return {
        "structurally_valid": not errors,
        "invoice_count": len(groups),
        "preview": preview,
        "documents": list(groups.values()),
        "errors": errors,
        "review_notes": [
            "Preview only: no database records were saved.",
            "GSTIN checks cover structure, not checksum or registration.",
            "Business ownership and existing database duplicates are not checked yet.",
            "Tax rates, place of supply, reverse charge and ITC eligibility "
            "still require review. A clean preview is not filing approval.",
        ],
    }

"""Offline one-to-one invoice matching and review-only exception explanations."""
from datetime import date
from difflib import SequenceMatcher
import math
import re
from decimal import Decimal, InvalidOperation
from utils.upload_safety import csv_rows

import pandas as pd

FIELDS = ["supplier_gstin", "invoice_no", "invoice_date", "taxable_value", "tax_amount"]
KINDS = ["matched", "purchase_register_only", "gstr2b_only", "value_mismatch", "tax_mismatch", "possible_duplicate"]
MAX_FUZZY_COMPARISONS = 50000


def normalize_csv(upload):
    """Normalize an uploaded invoice file while retaining its source row number."""
    _,rows=csv_rows(upload,FIELDS)
    output = []
    for row_number, row in rows:
        try:
            date_text=row['invoice_date'].strip()
            if not re.fullmatch(r'\d{4}-\d{2}-\d{2}',date_text):raise ValueError('date must be YYYY-MM-DD')
            try:when = date.fromisoformat(date_text).isoformat()
            except ValueError:raise ValueError('date must be YYYY-MM-DD') from None
            def amount(value):
                value=value.strip()
                if not re.fullmatch(r'(?:\d+|\d{1,3}(?:,\d{3})+|\d{1,2}(?:,\d{2})*,\d{3})(?:\.\d{1,2})?',value):raise ValueError('amount must be a non-negative number with at most two decimal places')
                value=Decimal(value.replace(',',''))
                if value>Decimal('1000000000000'):raise ValueError('amount or quantity is too large')
                return float(value)
            taxable=amount(row['taxable_value']);tax=amount(row['tax_amount'])
            gstin = re.sub(r"\s+", "", row['supplier_gstin']).upper()
            invoice = re.sub(r"[^A-Z0-9]", "", row['invoice_no'].upper())
            if not gstin or not invoice:
                raise ValueError("supplier GSTIN and invoice number are required")
            output.append({"gstin": gstin, "invoice": invoice, "date": when,
                           "taxable": round(taxable, 2), "tax": round(tax, 2),
                           "row": row_number, "original_invoice": row['invoice_no'].strip()})
        except (ValueError,InvalidOperation) as exc:
            raise ValueError(f"Invoice CSV row {row_number}: {exc}") from exc
    return output


def _explanation(kind, a, b, method):
    if kind == "purchase_register_only":
        return ("This purchase register invoice has no matching GSTR-2B row.",
                "Verify the invoice number and supplier details against the uploaded files; ask the supplier to review if needed.")
    if kind == "gstr2b_only":
        return ("This GSTR-2B invoice has no matching purchase register row.",
                "Check whether this invoice belongs in the purchase register and review the source document.")
    if kind == "possible_duplicate":
        return ("The same supplier and normalized invoice number appears more than once in this uploaded file.",
                "Compare the source rows and remove or correct a duplicate only after checking the invoices.")
    if kind == "value_mismatch":
        return (f"The paired invoices differ by ₹{abs(a['taxable'] - b['taxable']):,.2f} in taxable value.",
                "Compare taxable values on both uploaded rows with the supplier invoice.")
    if kind == "tax_mismatch":
        return (f"The paired invoices differ by ₹{abs(a['tax'] - b['tax']):,.2f} in tax amount.",
                "Compare tax amounts on both uploaded rows with the supplier invoice.")
    return (f"The two records matched using {method} matching.", "No exception to review for this pair.")


def reconcile(purchases, gstr2b, fuzzy=True, amount_tolerance=1.0):
    """Match exact first, then dates within 3 days, then optional close invoice numbers."""
    tolerance = float(amount_tolerance)
    if not math.isfinite(tolerance) or tolerance < 0:
        raise ValueError("Amount tolerance must be a nonnegative finite number")
    left, right = normalize_csv(purchases), normalize_csv(gstr2b)
    results, used_l, used_r = [], set(), set()

    def add(kind, a=None, b=None, method="none"):
        explanation, action = _explanation(kind, a, b, method)
        results.append({"classification": kind, "supplier_gstin": (a or b)["gstin"],
                        "purchase_invoice": a["original_invoice"] if a else "",
                        "gstr2b_invoice": b["original_invoice"] if b else "",
                        "purchase_row": a["row"] if a else "", "gstr2b_row": b["row"] if b else "",
                        "purchase_date": a["date"] if a else "", "gstr2b_date": b["date"] if b else "",
                        "taxable_difference": round(a["taxable"] - b["taxable"], 2) if a and b else "",
                        "tax_difference": round(a["tax"] - b["tax"], 2) if a and b else "",
                        "match_method": method, "explanation": explanation, "suggested_action": action})

    # Keep the first occurrence for matching and explicitly report later copies.
    for data, used, side in [(left, used_l, "purchase"), (right, used_r, "gstr2b")]:
        seen = set()
        for i, row in enumerate(data):
            key = (row["gstin"], row["invoice"])
            if key in seen:
                add("possible_duplicate", row if side == "purchase" else None,
                    row if side == "gstr2b" else None, "duplicate in " + side)
                used.add(i)
            else:
                seen.add(key)

    fuzzy_comparisons=0
    for pass_no in range(3 if fuzzy else 2):
        for i, a in enumerate(left):
            if i in used_l:
                continue
            candidates = []
            for j, b in enumerate(right):
                if j in used_r or a["gstin"] != b["gstin"]:
                    continue
                same = a["invoice"] == b["invoice"]
                if (pass_no < 2 and not same) or (pass_no == 2 and same):continue
                days = abs((date.fromisoformat(a["date"]) - date.fromisoformat(b["date"])).days)
                similar=False
                if pass_no==2 and days<=3 and abs(a["taxable"]-b["taxable"])<=max(100,tolerance):
                    fuzzy_comparisons+=1
                    if fuzzy_comparisons>MAX_FUZZY_COMPARISONS:raise ValueError('Too many fuzzy comparisons; narrow the files or turn off fuzzy matching.')
                    similar=SequenceMatcher(None,a['invoice'],b['invoice']).ratio()>=.85
                if ((pass_no == 0 and same and days == 0) or
                    (pass_no == 1 and same and days <= 3) or
                    (pass_no == 2 and not same and similar and days <= 3)):
                    candidates.append((days, abs(a["taxable"] - b["taxable"]), j))
            if not candidates:
                continue
            _, _, j = min(candidates)
            b = right[j]
            used_l.add(i)
            used_r.add(j)
            method = ["exact", "date tolerant", "fuzzy invoice number"][pass_no]
            kind = ("value_mismatch" if abs(a["taxable"] - b["taxable"]) > tolerance else
                    "tax_mismatch" if abs(a["tax"] - b["tax"]) > tolerance else "matched")
            add(kind, a, b, method)
    for i, a in enumerate(left):
        if i not in used_l:
            add("purchase_register_only", a)
    for j, b in enumerate(right):
        if j not in used_r:
            add("gstr2b_only", b=b)

    frame = pd.DataFrame(results)
    counts = {name: int((frame.classification == name).sum()) for name in KINDS}
    counts["unmatched_invoices"] = counts["purchase_register_only"] + counts["gstr2b_only"]
    counts["taxable_difference_inr"] = float(round(pd.to_numeric(frame.taxable_difference, errors="coerce").abs().sum(), 2))
    counts["tax_difference_inr"] = float(round(pd.to_numeric(frame.tax_difference, errors="coerce").abs().sum(), 2))
    counts["amount_tolerance_inr"] = tolerance
    supplier_rows = []
    for gstin, group in frame.groupby("supplier_gstin", sort=True):
        row = {"supplier_gstin": gstin}
        row.update({kind: int((group.classification == kind).sum()) for kind in KINDS})
        row["exceptions"] = len(group) - row["matched"]
        supplier_rows.append(row)
    counts["supplier_summary"] = sorted(supplier_rows, key=lambda row: (-row["exceptions"], row["supplier_gstin"]))
    return counts, frame

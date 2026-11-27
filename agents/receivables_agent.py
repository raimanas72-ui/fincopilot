from services.business_context import business_id
"""Customer balances, invoice age and reviewable follow-up drafts."""
from datetime import date, timedelta
from decimal import Decimal

import pandas as pd

from database import connection, dues

PAYMENT_TERMS_DAYS = 30
COLUMNS = ["customer", "outstanding_balance", "overdue_amount", "oldest_unpaid_sale_date",
           "days_overdue", "unpaid_invoices", "risk_label", "transaction_ids"]


def get_dues():
    return {"customer_dues_inr": dues()}


def customer_balances(as_of=None):
    """Apply customer receipts to oldest credit sales first; calculate ages from 30-day terms."""
    as_of = as_of or date.today()
    with connection() as db:
        rows = db.execute("""SELECT id,date,type,party,amount FROM transactions
          WHERE business_id=? AND date<=? AND
          ((type='sale' AND status='unpaid') OR type='customer_payment')
          ORDER BY party,date,id""", (business_id(), as_of.isoformat())).fetchall()
    grouped = {}
    for row in rows:
        grouped.setdefault(row["party"], []).append(dict(row))
    result = []
    for party, items in grouped.items():
        sales = [r for r in items if r["type"] == "sale"]
        remaining_payment = sum((Decimal(str(r["amount"])) for r in items if r["type"] == "customer_payment"), Decimal(0))
        open_sales = []
        for sale in sales:
            amount = Decimal(str(sale["amount"]))
            applied = min(amount, remaining_payment)
            remaining_payment -= applied
            open_amount = amount - applied
            if open_amount > 0:
                days = max(0, (as_of - (date.fromisoformat(sale["date"]) + timedelta(days=PAYMENT_TERMS_DAYS))).days)
                open_sales.append((sale, open_amount, days))
        if not open_sales:
            continue
        overdue = sum((amount for _, amount, days in open_sales if days > 0), Decimal(0))
        max_days = max(days for _, _, days in open_sales)
        result.append({"customer": party,
                       "outstanding_balance": round(float(sum(x[1] for x in open_sales)), 2),
                       "overdue_amount": round(float(overdue), 2),
                       "oldest_unpaid_sale_date": min(x[0]["date"] for x in open_sales),
                       "days_overdue": max_days,
                       "unpaid_invoices": len(open_sales),
                       "risk_label": "High Risk" if max_days > 30 else "Watch" if max_days > 0 else "Good",
                       "transaction_ids": [x[0]["id"] for x in open_sales]})
    return pd.DataFrame(result, columns=COLUMNS).sort_values("outstanding_balance", ascending=False).reset_index(drop=True) if result else pd.DataFrame(columns=COLUMNS)


def resolve_customer(name, balances):
    """Only accept an exact case-insensitive customer name; never guess a recipient."""
    matches = balances[balances.customer.str.casefold() == str(name).strip().casefold()]
    if len(matches) != 1:
        raise ValueError("Select an exact customer name from the receivables list.")
    return matches.iloc[0].to_dict()


def reminder(customer):
    """Create a polite local draft from verified values; no delivery action."""
    name = customer["customer"]
    amount = f"₹{customer['outstanding_balance']:,.2f}"
    canonical = (f"Hello {name}, I hope you are well. Our records show an outstanding balance of {amount}. "
                 "Could you please review it and let us know when payment may be possible? "
                 "If you have already paid, please share the payment details so we can update our records. Thank you.")
    try:
        from services.llm import ask_json
        obj = ask_json("Draft a courteous payment reminder. Preserve the customer name and exact currency amount. "
                       "Do not claim a legal due date, add other figures, or imply that a message was sent. "
                       "Return JSON with one key: message.", canonical)
        draft = str(obj.get("message", ""))
        if name.casefold() in draft.casefold() and amount in draft and len(draft) < 700:
            return draft
    except Exception:
        pass
    return canonical

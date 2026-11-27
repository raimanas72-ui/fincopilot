from services.locale_runtime import source_text
from services.business_context import business_id
"""Deterministic, source-backed daily alerts for the local demo business."""
from datetime import date, timedelta

import pandas as pd

from agents.receivables_agent import customer_balances
from database import connection, latest_reconciliation
from utils.forecasting import forecast


def generate(opening_cash=0.0, as_of=None):
    """Return prioritized alerts with an explanation, action, and record references."""
    as_of = as_of or date.today()
    alerts = []

    def add(priority, category, what, why, action, sources):
        alerts.append({"priority": priority, "category": category, "what": what,
                       "why": why, "next_action": action, "sources": sources,
                       "translation": {field:getattr(value,'translation',{'key':str(value),'values':{}}) for field,value in [('what',what),('why',why),('next_action',action)]}})

    balances = customer_balances(as_of)
    overdue = balances[balances.overdue_amount > 0]
    if not overdue.empty:
        total = round(float(overdue.overdue_amount.sum()), 2)
        ids = [int(i) for row in overdue.transaction_ids for i in row]
        add(1, "Overdue receivables", source_text('₹{v0} is overdue across {v1} customer(s).', v0=format(total, ',.2f'), v1=len(overdue)),
            "Delayed receipts can reduce cash available for upcoming payments.",
            "Review the customer balances and prepare follow-ups for the largest overdue amounts.",
            {"transaction_ids": ids, "payment_terms_days": 30, "as_of": as_of.isoformat()})
        for _, row in overdue.sort_values("overdue_amount", ascending=False).head(2).iterrows():
            add(2, "Customer follow-up", source_text('{v0} has ₹{v1} overdue ({v2} day(s)).', v0=row.customer, v1=format(row.overdue_amount, ',.2f'), v2=int(row.days_overdue)),
                "This is one of the largest overdue balances.",
                source_text('Review the records and draft a polite reminder for {v0}.', v0=row.customer),
                {"transaction_ids": [int(i) for i in row.transaction_ids], "customer": row.customer})

    projection = forecast(float(opening_cash), today=as_of)
    negatives = projection[projection.closing_cash < 0]
    if not negatives.empty:
        first = negatives.iloc[0]
        add(1, "Cash outlook", source_text('Projected cash falls to ₹{v0} in the week of {v1}.', v0=format(first.closing_cash, ',.2f'), v1=first.week),
            "The eight-week moving average suggests planned outflows may exceed available cash.",
            "Review upcoming spending and follow up on expected customer receipts.",
            {"calculation": "eight complete weeks moving average", "opening_cash": float(opening_cash),
             "week": first.week, "as_of": as_of.isoformat()})

    latest = latest_reconciliation()
    if latest:
        summary = latest["summary"]
        count = (summary.get("purchase_register_only", 0) + summary.get("gstr2b_only", 0) +
                 summary.get("value_mismatch", 0) + summary.get("tax_mismatch", 0) +
                 summary.get("possible_duplicate", 0))
        if count:
            rows = [{"supplier_gstin": x.get("supplier_gstin"), "purchase_row": x.get("purchase_row"),
                     "gstr2b_row": x.get("gstr2b_row")} for x in latest["exceptions"][:10]]
            add(3, "GSTR-2B review", source_text('The latest offline comparison has {v0} invoice exception(s).', v0=count),
                "Missing, different, or duplicate invoices need a human check before relying on the records.",
                "Open GSTR-2B review and inspect the supplier exceptions.",
                {"reconciliation_run_id": latest["run_id"], "source_rows": rows})

    start_recent = as_of - timedelta(days=6)
    start_previous = start_recent - timedelta(days=28)
    with connection() as db:
        expenses = pd.read_sql_query("""SELECT id,date,item,amount FROM transactions
          WHERE business_id=? AND type='expense' AND date>=? AND date<=?""",
          db, params=(business_id(), start_previous.isoformat(), as_of.isoformat()))
        duplicates = db.execute("""SELECT date,type,party,item,amount,COUNT(*) n,GROUP_CONCAT(id) ids
          FROM transactions WHERE business_id=? AND date<=?
          GROUP BY date,type,party,item,amount HAVING COUNT(*)>1 ORDER BY n DESC LIMIT 5""",
          (business_id(), as_of.isoformat())).fetchall()
    if not expenses.empty:
        recent = expenses[expenses.date >= start_recent.isoformat()]
        previous = expenses[expenses.date < start_recent.isoformat()]
        for item, group in recent.groupby("item"):
            current = float(group.amount.sum())
            prior_weekly = float(previous[previous.item == item].amount.sum()) / 4
            if current >= 1000 and current > 2 * max(prior_weekly, 250):
                add(4, "Expense spike", source_text('{v0} spending reached ₹{v1} in the last seven days.', v0=item, v1=format(current, ',.2f')),
                    source_text('The previous four-week average was ₹{v0} per week.', v0=format(prior_weekly, ',.2f')),
                    source_text('Review the recent {v0} entries for expected or duplicate costs.', v0=item),
                    {"transaction_ids": [int(x) for x in group.id], "baseline_start": start_previous.isoformat(),
                     "recent_start": start_recent.isoformat()})
    for row in duplicates:
        add(4, "Possible duplicate", source_text('{v0} identical {v1} entries for {v2} on {v3}.', v0=row['n'], v1=row['type'], v2=row['party'], v3=row['date']),
            "Repeated entries can distort dashboard totals and forecasts.",
            "Check the listed transaction IDs and delete a duplicate only after verifying it.",
            {"transaction_ids": [int(x) for x in row["ids"].split(",")]})

    alerts.sort(key=lambda x: x["priority"])
    return alerts


def spoken_summary(alerts):
    """Speak only the highest-priority three to five available alerts."""
    if not alerts:
        return "No priority alerts were found in the current records."
    selected = alerts[:5] if len(alerts) >= 3 else alerts
    return "Today, focus on: " + " ".join(x["what"] for x in selected)

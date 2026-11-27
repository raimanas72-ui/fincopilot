from services.business_context import business_id
"""Four-week moving-average cash forecast; credit sales are not cash inflows."""
from datetime import date, timedelta
import pandas as pd
from database import connection


def forecast(opening_balance, late=False, weeks_history=8, today=None):
    """Average complete recent weeks, then project four weekly cash buckets."""
    today = today or date.today()
    week_start = today - timedelta(days=today.weekday())
    start = week_start - timedelta(weeks=weeks_history)
    with connection() as db:
        rows = db.execute("""SELECT date,type,status,amount FROM transactions
          WHERE business_id=? AND date>=? AND date<?""", (business_id(),start.isoformat(),week_start.isoformat())).fetchall()
    buckets = [{"inflows":0.0,"customer_payments":0.0,"outflows":0.0} for _ in range(weeks_history)]
    for row in rows:
        i = (date.fromisoformat(row["date"])-start).days // 7
        if row["type"] == "customer_payment":
            buckets[i]["customer_payments"] += row["amount"]
        elif row["type"] == "sale" and row["status"] == "paid":
            buckets[i]["inflows"] += row["amount"]
        elif row["type"] == "supplier_payment" or (row["type"] in {"purchase","expense"} and row["status"] == "paid"):
            buckets[i]["outflows"] += row["amount"]
    avg_direct = sum(x["inflows"] for x in buckets)/weeks_history
    avg_customer = sum(x["customer_payments"] for x in buckets)/weeks_history
    avg_out = sum(x["outflows"] for x in buckets)/weeks_history
    balance = float(opening_balance)
    result = []
    for i in range(4):
        # A seven-day delay shifts expected customer receipts by one bucket.
        receipts = avg_customer if (not late or i > 0) else 0
        inflow = avg_direct + receipts
        balance += inflow - avg_out
        result.append({"week":(week_start+timedelta(weeks=i)).isoformat(),
                       "projected_inflows":round(inflow,2), "projected_outflows":round(avg_out,2),
                       "closing_cash":round(balance,2)})
    return pd.DataFrame(result)

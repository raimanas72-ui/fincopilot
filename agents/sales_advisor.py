from services.business_context import business_id

"""Sales explanations grounded in fixed, business-scoped ledger queries."""
from datetime import date, timedelta
from decimal import Decimal, ROUND_HALF_UP
import calendar

from database import connection, month_bounds


def money(value):
    value = Decimal(str(value)).quantize(
        Decimal("0.01"), rounding=ROUND_HALF_UP
    )
    sign = "-" if value < 0 else ""
    whole, fraction = f"{abs(value):.2f}".split(".")
    tail = whole[-3:]
    head = whole[:-3]
    groups = []
    while head:
        groups.insert(0, head[-2:])
        head = head[:-2]
    digits = ",".join(groups + [tail])
    return f"{sign}\u20b9{digits}.{fraction}"


def _period(db, start, end):
    rows = db.execute("""
        SELECT date, party, amount, status
        FROM transactions
        WHERE business_id=? AND type='sale' AND date>=? AND date<?
        ORDER BY date, id
    """, (business_id(), start, end)).fetchall()

    total = Decimal("0")
    paid = Decimal("0")
    unpaid = Decimal("0")
    customers = {}
    for row in rows:
        amount = Decimal(str(row["amount"]))
        total += amount
        if row["status"] == "paid":
            paid += amount
        elif row["status"] == "unpaid":
            unpaid += amount
        customers[row["party"]] = customers.get(
            row["party"], Decimal("0")
        ) + amount

    ranked = sorted(customers.items(), key=lambda item: item[1], reverse=True)
    return {
        "start": start,
        "end_exclusive": end,
        "sales_inr": float(total),
        "sale_count": len(rows),
        "customer_count": len(customers),
        "paid_status_sales_inr": float(paid),
        "unpaid_status_sales_inr": float(unpaid),
        "last_sale_date": rows[-1]["date"] if rows else None,
        "top_customer": (
            {"name": ranked[0][0], "sales_inr": float(ranked[0][1])}
            if ranked else None
        ),
    }


def sales_review(month):
    start, end = month_bounds(month)
    start_date = date.fromisoformat(start)
    today = date.today()
    label = start_date.strftime("%B %Y")

    if start_date > today:
        return (
            {"month": month, "future_period": True},
            f"{label} is in the future. Select the current month or an "
            "earlier month to review actual sales."
        )

    previous_last = start_date - timedelta(days=1)
    previous_start = previous_last.replace(day=1)
    current_month = (start_date.year, start_date.month) == (
        today.year, today.month
    )

    if current_month:
        end = (today + timedelta(days=1)).isoformat()
        matching_day = min(
            today.day,
            calendar.monthrange(previous_start.year, previous_start.month)[1]
        )
        previous_end = (
            previous_start.replace(day=matching_day) + timedelta(days=1)
        ).isoformat()
        period_label = f"{label}, through {today.day} {today.strftime('%B')}"
        comparison_label = (
            f"the first {matching_day} days of "
            f"{previous_start.strftime('%B %Y')}"
        )
    else:
        previous_end = start
        period_label = label
        comparison_label = previous_start.strftime("%B %Y")

    with connection() as db:
        current = _period(db, start, end)
        previous = _period(
            db, previous_start.isoformat(), previous_end
        )

    result = {
        "month": month,
        "sales_inr": current["sales_inr"],
        "current_period": current,
        "comparison_period": previous,
        "comparison_label": comparison_label,
        "completeness_verified": False,
    }

    if not current["sale_count"]:
        return result, (
            f"I found no recorded sales for {period_label}. This does not "
            "necessarily mean the shop made no sales; entries may be missing. "
            "Check that sales have been entered or imported for this period "
            "before using it to judge business performance."
        )

    paragraphs = [
        f"Your recorded sales for {period_label} totalled "
        f"{money(current['sales_inr'])}, across "
        f"{current['sale_count']} sale entries and "
        f"{current['customer_count']} customer names."
    ]

    if previous["sale_count"]:
        change = (
            Decimal(str(current["sales_inr"]))
            - Decimal(str(previous["sales_inr"]))
        )
        result["recorded_sales_change_inr"] = float(change)
        if change:
            direction = "higher" if change > 0 else "lower"
            paragraphs.append(
                f"That is {money(abs(change))} {direction} than the "
                f"{money(previous['sales_inr'])} recorded for "
                f"{comparison_label}. This compares the entries available "
                "in the ledger. Confirm both periods are fully entered "
                "before treating the difference as a business trend."
            )
        else:
            paragraphs.append(
                f"The recorded total matches {comparison_label}. "
                "Check that both periods are fully entered before "
                "drawing a performance conclusion."
            )
    else:
        paragraphs.append(
            f"There are no sale entries for {comparison_label}, so I "
            "cannot make a reliable comparison with the previous period."
        )

    top = current["top_customer"]
    if top:
        paragraphs.append(
            f"Your largest recorded customer by sales was {top['name']}, "
            f"accounting for {money(top['sales_inr'])}. Review their recent "
            "orders and payment history when planning your next follow-up."
        )

    if current["unpaid_status_sales_inr"] > 0:
        paragraphs.append(
            f"Sales totalling {money(current['unpaid_status_sales_inr'])} "
            "are marked unpaid in this period. Later customer payments "
            "may have reduced what is owed, so check the current Receivables "
            "page before contacting customers. Prioritise confirmed overdue "
            "balances rather than assuming every credit sale is overdue."
        )

    paragraphs.append(
        "Sales alone do not tell us your profit or available cash. "
        "A useful next step is to review this period's purchases and "
        "expenses alongside cash inflows and outflows. "
        "Are you mainly trying to improve sales, protect profit, "
        "or collect customer payments?"
    )
    return result, "\n\n".join(paragraphs)


def sales_voice_briefing(result, full_answer):
    """Short speech from verified sales facts, without another model call."""
    from datetime import date, timedelta
    import calendar

    current = result.get("current_period")
    if not current or not current.get("sale_count"):
        return full_answer

    start = date.fromisoformat(current["start"])
    last = date.fromisoformat(current["end_exclusive"]) - timedelta(days=1)
    label = start.strftime("%B %Y")

    if last.day < calendar.monthrange(start.year, start.month)[1]:
        label += f", through {last.day} {last.strftime('%B')}"

    opening = (
        f"Your recorded sales for {label} totalled "
        f"{money(current['sales_inr'])}. "
    )

    if current.get("unpaid_status_sales_inr", 0) > 0:
        return (
            opening
            + "Some sales are marked unpaid, but later payments may have "
            "reduced those balances. Check current receivables before "
            "following up with customers. The full breakdown is on screen."
        )

    return (
        opening
        + "Sales alone do not show your profit or available cash. "
        "Next, review your costs and cash flow alongside these sales. "
        "The full breakdown is on screen."
    )

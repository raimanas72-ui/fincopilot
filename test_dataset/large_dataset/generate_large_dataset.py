"""Rebuild the deterministic, fictional Fincopilot scale-test CSVs."""
import csv
import json
import random
from collections import Counter
from datetime import date, timedelta
from pathlib import Path

SEED = 230911484
AS_OF = date(2026, 10, 23)
START = date(2025, 5, 1)
ROOT = Path(__file__).resolve().parent
RNG = random.Random(SEED)

TX_COLUMNS = ["date", "type", "party", "item", "quantity", "amount", "payment_mode", "status"]
INV_COLUMNS = ["supplier_gstin", "invoice_no", "invoice_date", "taxable_value", "tax_amount"]
CUSTOMERS = [f"Demo Customer {i:03d}" for i in range(1, 121)]
SUPPLIERS = [f"Demo Supplier {i:03d}" for i in range(1, 65)]
GSTINS = [f"29ABCDE{1000+i:04d}F1Z5" for i in range(64)]
GOODS = ["Rice bags", "Spices", "Tea cartons", "Cooking oil", "Snacks", "Packaging", "Cleaning goods", "Dry fruits"]
EXPENSES = ["Rent", "Transport", "Electricity", "Wages", "Storage", "Repairs", "Internet", "Packaging", "Fuel"]


def random_day(recent_share=0.40):
    if RNG.random() < recent_share:
        return AS_OF - timedelta(days=RNG.randrange(0, 112))
    return START + timedelta(days=RNG.randrange((AS_OF - START).days + 1))


def transaction(when, kind, party, item, amount, mode):
    return {"date": when.isoformat(), "type": kind, "party": party, "item": item,
            "quantity": 1 if kind.endswith("payment") or kind == "expense" else RNG.randint(1, 24),
            "amount": f"{amount:.2f}", "payment_mode": mode,
            "status": "unpaid" if mode == "credit" else "paid"}


def write_csv(filename, columns, rows):
    with (ROOT / filename).open("w", encoding="utf-8", newline="") as stream:
        writer = csv.DictWriter(stream, fieldnames=columns)
        writer.writeheader()
        writer.writerows(rows)


def build_transactions():
    rows, credit_sales, credit_purchases, paid_sales = [], [], [], []

    # Each group has a distinct age so Good, Watch, and High Risk are present.
    for group, count in (("high", 2600), ("watch", 600), ("good", 400)):
        for _ in range(count):
            if group == "high":
                when = START + timedelta(days=RNG.randrange((AS_OF - START).days - 69))
                customer = RNG.choice(CUSTOMERS[:60])
            elif group == "watch":
                when = AS_OF - timedelta(days=RNG.randrange(31, 59))
                customer = RNG.choice(CUSTOMERS[60:90])
            else:
                when = AS_OF - timedelta(days=RNG.randrange(0, 30))
                customer = RNG.choice(CUSTOMERS[90:])
            amount = round(RNG.uniform(1800, 16500), 2)
            row = transaction(when, "sale", customer, RNG.choice(GOODS), amount, "credit")
            rows.append(row)
            credit_sales.append(row)

    for _ in range(4752):
        row = transaction(random_day(), "sale", RNG.choice(CUSTOMERS), RNG.choice(GOODS),
                          round(RNG.uniform(1200, 10500), 2), RNG.choice(["cash", "upi", "bank"]))
        rows.append(row)
        paid_sales.append(row)
    # Extra copies are deliberate; importing twice would introduce more.
    rows.extend(dict(row) for row in RNG.sample(paid_sales, 48))

    for _ in range(3300):
        mode = "credit" if RNG.random() < .26 else RNG.choice(["cash", "upi", "bank"])
        row = transaction(random_day(), "purchase", RNG.choice(SUPPLIERS), RNG.choice(GOODS),
                          round(RNG.uniform(4000, 19500), 2), mode)
        rows.append(row)
        if mode == "credit":
            credit_purchases.append(row)

    for _ in range(1790):
        rows.append(transaction(random_day(), "expense", "Business operations", RNG.choice(EXPENSES),
                                round(RNG.uniform(250, 6200), 2), RNG.choice(["cash", "upi", "bank"])))
    for i in range(10):
        rows.append(transaction(AS_OF - timedelta(days=i % 6), "expense", "Business operations",
                                "Cold storage repairs", 6500 + 430 * i, "bank"))

    for sale in RNG.sample(credit_sales[:2600], 1200):
        sale_date = date.fromisoformat(sale["date"])
        pay_day = sale_date + timedelta(days=RNG.randrange(1, (AS_OF - sale_date).days + 1))
        rows.append(transaction(pay_day, "customer_payment", sale["party"], "Customer receipt",
                                round(float(sale["amount"]) * RNG.uniform(.15, .8), 2),
                                RNG.choice(["cash", "upi", "bank"])))

    for purchase in RNG.sample(credit_purchases, 300):
        purchase_date = date.fromisoformat(purchase["date"])
        later_days = (AS_OF - purchase_date).days
        pay_day = purchase_date + timedelta(days=RNG.randrange(1, later_days + 1)) if later_days else purchase_date
        rows.append(transaction(pay_day, "supplier_payment", purchase["party"], "Supplier settlement",
                                round(float(purchase["amount"]) * RNG.uniform(.2, .7), 2),
                                RNG.choice(["cash", "upi", "bank"])))

    assert len(rows) == 15000
    rows.sort(key=lambda r: (r["date"], r["type"], r["party"], r["item"], r["amount"]))
    write_csv("transactions.csv", TX_COLUMNS, rows)
    return rows


def build_invoices():
    scenarios = (["exact"] * 1920 + ["normalized"] * 80 + ["date_tolerant"] * 80 +
                 ["fuzzy"] * 80 + ["value_mismatch"] * 70 + ["tax_mismatch"] * 70 +
                 ["purchase_only"] * 80)
    # Mix scenarios through time and suppliers while keeping invoice numbers unique.
    RNG.shuffle(scenarios)
    purchases, gstr, scenario_rows = [], [], []
    for i, kind in enumerate(scenarios, 1):
        supplier = GSTINS[(i - 1) % len(GSTINS)]
        when = AS_OF - timedelta(days=8 + RNG.randrange(0, 350))
        number = f"INV-{i:06d}"
        value = round(800 + i * 11.37, 2)
        tax = round(value * .18, 2)
        purchase = {"supplier_gstin": supplier, "invoice_no": number,
                    "invoice_date": when.isoformat(), "taxable_value": f"{value:.2f}",
                    "tax_amount": f"{tax:.2f}"}
        purchases.append(purchase)
        scenario_rows.append({"scenario": kind, "supplier_gstin": supplier, "invoice_no": number})
        if kind == "purchase_only":
            continue
        partner = dict(purchase)
        if kind == "normalized":
            partner["invoice_no"] = f"inv/{i:06d}"
        elif kind == "date_tolerant":
            partner["invoice_date"] = (when + timedelta(days=RNG.choice([-3, -2, -1, 1, 2, 3]))).isoformat()
        elif kind == "fuzzy":
            partner["invoice_no"] = f"INV-{i:06d}A"
        elif kind == "value_mismatch":
            partner["taxable_value"] = f"{value + 51.25:.2f}"
        elif kind == "tax_mismatch":
            partner["tax_amount"] = f"{tax + 13.50:.2f}"
        gstr.append(partner)

    for i in range(80):
        when = AS_OF - timedelta(days=8 + RNG.randrange(0, 350))
        value = 1200 + 35 * i
        gstr.append({"supplier_gstin": GSTINS[i % len(GSTINS)],
                     "invoice_no": f"EXTRA-{i+1:06d}", "invoice_date": when.isoformat(),
                     "taxable_value": f"{value:.2f}", "tax_amount": f"{value*.18:.2f}"})

    purchases.extend(dict(row) for row in RNG.sample(purchases, 20))
    gstr.extend(dict(row) for row in RNG.sample(gstr, 20))
    assert len(purchases) == len(gstr) == 2400
    RNG.shuffle(purchases)
    RNG.shuffle(gstr)
    write_csv("purchase_register.csv", INV_COLUMNS, purchases)
    write_csv("gstr2b.csv", INV_COLUMNS, gstr)
    return purchases, gstr, scenario_rows


def main():
    ledger = build_transactions()
    purchases, gstr, scenarios = build_invoices()
    summary = {"seed": SEED, "as_of": AS_OF.isoformat(),
               "transactions_rows": len(ledger), "purchase_register_rows": len(purchases),
               "gstr2b_rows": len(gstr), "transaction_types": dict(Counter(row["type"] for row in ledger)),
               "invoice_scenarios": dict(Counter(row["scenario"] for row in scenarios)),
               "expected_reconciliation_at_tolerance_1": {
                   "matched": 2160, "purchase_register_only": 80, "gstr2b_only": 80,
                   "value_mismatch": 70, "tax_mismatch": 70, "possible_duplicate": 40},
               "verified_as_of_2026_10_23": {
                   "october_sales_inr": 6051367.72, "october_costs_inr": 5289941.63,
                   "october_estimated_profit_inr": 761426.09,
                   "customer_dues_inr": 27784116.16,
                   "overdue_inr": 24183126.11,
                   "high_risk_customers": 60, "watch_customers": 30, "good_customers": 30,
                   "first_week_closing_cash_with_10000_opening_inr": -143343.22}}
    (ROOT / "expected_results.json").write_text(json.dumps(summary, indent=2), encoding="utf-8")
    print(json.dumps(summary, indent=2))


if __name__ == "__main__":
    main()

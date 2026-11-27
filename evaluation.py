"""Run with: python evaluation.py — focused checks for the three extensions."""
from datetime import date
from io import StringIO
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch

import database
from agents.briefing_agent import generate
from agents.receivables_agent import customer_balances
from utils.matching import reconcile

GSTIN = "29ABCDE0001F1Z5"
HEAD = "supplier_gstin,invoice_no,invoice_date,taxable_value,tax_amount\n"


def csv(*lines):
    return StringIO(HEAD + "\n".join(lines) + "\n")


def sale(when, party, amount, mode="credit", kind="sale", item="Stock"):
    return database.insert_transaction({"date": when, "type": kind, "party": party,
        "item": item, "quantity": 1, "amount": amount, "payment_mode": mode,
        "status": "unpaid" if mode == "credit" else "paid"})


class ExtensionEvaluation(unittest.TestCase):
    def setUp(self):
        self.directory = TemporaryDirectory()
        self.patch = patch.object(database, "DB_PATH", Path(self.directory.name) / "demo.db")
        self.patch.start()
        database.init_db()

    def tearDown(self):
        self.patch.stop()
        self.directory.cleanup()

    def test_fuzzy_date_and_tolerance(self):
        left = csv(f"{GSTIN},INV-001,2026-10-01,1000,180")
        right = csv(f"{GSTIN},INV-001A,2026-10-03,1004,180")
        summary, rows = reconcile(left, right, amount_tolerance=5)
        self.assertEqual(summary["matched"], 1)
        self.assertEqual(rows.iloc[0].match_method, "fuzzy invoice number")
        summary, rows = reconcile(csv(f"{GSTIN},INV-001,2026-10-01,1000,180"),
                                  csv(f"{GSTIN},INV-001A,2026-10-03,1004,180"), amount_tolerance=1)
        self.assertEqual(summary["value_mismatch"], 1)
        self.assertIn("₹4.00", rows.iloc[0].explanation)

    def test_duplicate_source_rows_are_not_silently_matched(self):
        purchase = csv(f"{GSTIN},INV-001,2026-10-01,1000,180",
                       f"{GSTIN},INV 001,2026-10-02,1000,180")
        summary, rows = reconcile(purchase, csv(f"{GSTIN},INV-001,2026-10-01,1000,180"))
        self.assertEqual(summary["possible_duplicate"], 1)
        self.assertEqual(summary["matched"], 1)
        self.assertEqual(rows[rows.classification == "possible_duplicate"].iloc[0].purchase_row, 3)
        self.assertEqual(summary["supplier_summary"][0]["exceptions"], 1)

    def test_overdue_fifo_and_risk_labels(self):
        old_id = sale("2026-08-01", "Sharma Stores", 1000)
        sale("2026-09-20", "Sharma Stores", 500)
        sale("2026-10-10", "Patel Mart", 300)
        sale("2026-10-15", "Sharma Stores", 600, mode="upi", kind="customer_payment")
        balances = customer_balances(date(2026, 10, 22)).set_index("customer")
        sharma = balances.loc["Sharma Stores"]
        self.assertEqual(sharma.outstanding_balance, 900)
        self.assertEqual(sharma.oldest_unpaid_sale_date, "2026-08-01")
        self.assertEqual(sharma.days_overdue, 52)
        self.assertEqual(sharma.risk_label, "High Risk")
        self.assertIn(old_id, sharma.transaction_ids)
        self.assertEqual(balances.loc["Patel Mart"].risk_label, "Good")

    def test_briefing_sources_and_priorities(self):
        old_id = sale("2026-08-01", "Sharma Stores", 1000)
        duplicate_a = sale("2026-10-10", "Patel Mart", 100, mode="cash")
        duplicate_b = sale("2026-10-10", "Patel Mart", 100, mode="cash")
        sale("2026-10-18", "Local Services", 5000, mode="cash", kind="expense", item="Transport")
        database.save_reconciliation({"purchase_register_only": 1, "gstr2b_only": 0,
                                      "value_mismatch": 0, "tax_mismatch": 0, "possible_duplicate": 0},
                                     [{"supplier_gstin": GSTIN, "purchase_row": 2, "gstr2b_row": ""}])
        alerts = generate(0, date(2026, 10, 22))
        categories = {a["category"] for a in alerts}
        self.assertTrue({"Overdue receivables", "Cash outlook", "GSTR-2B review",
                         "Expense spike", "Possible duplicate"}.issubset(categories))
        self.assertIn(old_id, next(a for a in alerts if a["category"] == "Overdue receivables")["sources"]["transaction_ids"])
        self.assertEqual({duplicate_a, duplicate_b}, set(next(a for a in alerts if a["category"] == "Possible duplicate")["sources"]["transaction_ids"]))
        self.assertEqual(alerts[0]["priority"], 1)
        self.assertTrue(all(a["what"] and a["why"] and a["next_action"] and a["sources"] for a in alerts))


if __name__ == "__main__":
    unittest.main(verbosity=2)

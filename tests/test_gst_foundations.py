import csv
import io
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

import database
from services.gst_import import preview_csv
from utils.gst_schema import ensure_gst_schema

ROOT = Path(__file__).resolve().parents[1]

class GSTFoundationTests(unittest.TestCase):
    def setUp(self):
        self.sample = (ROOT / 'data/gst/DEMO_ONLY_purchase_invoices.csv').read_text(encoding='utf-8-sig')

    def altered(self, **values):
        rows = list(csv.DictReader(io.StringIO(self.sample)))
        rows[0].update(values)
        out = io.StringIO(newline='')
        writer = csv.DictWriter(out, fieldnames=rows[0].keys())
        writer.writeheader()
        writer.writerows(rows)
        return out.getvalue()

    def test_demo_invoice_and_invalid_totals(self):
        self.assertTrue(preview_csv(self.sample)['structurally_valid'])
        self.assertFalse(preview_csv(self.altered(invoice_total='1180.01'))['structurally_valid'])

    def test_unsupported_reverse_charge_and_notes(self):
        self.assertFalse(preview_csv(self.altered(reverse_charge='1'))['structurally_valid'])
        self.assertFalse(preview_csv(self.altered(document_type='credit_note'))['structurally_valid'])

    def test_duplicate_line_rejected(self):
        lines = self.sample.splitlines()
        self.assertFalse(preview_csv('\n'.join([*lines, lines[1]]))['structurally_valid'])

    def test_foreign_keys_enforced_on_each_connection(self):
        with tempfile.TemporaryDirectory() as directory:
            with patch.object(database, 'DB_PATH', Path(directory) / 'test.db'):
                ensure_gst_schema()
                with database.connection() as db:
                    self.assertEqual(db.execute('PRAGMA foreign_keys').fetchone()[0], 1)
                    with self.assertRaises(database.sqlite3.IntegrityError):
                        db.execute("INSERT INTO gst_document_lines (document_id,line_number,description,taxable_value_paise,cgst_paise,sgst_utgst_paise,igst_paise,cess_paise) VALUES (999,1,'x',0,0,0,0,0)")

if __name__ == '__main__':
    unittest.main()

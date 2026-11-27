import os
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch
import database
from services.business_context import set_business
from agents import reporting_agent, voice_agent
from utils.matching import reconcile

ROOT = Path(__file__).resolve().parents[1]

class RegressionTests(unittest.TestCase):
    def test_reporting_uses_verified_sentence_without_an_extra_model_call(self):
        with patch.object(reporting_agent, 'phrase', side_effect=AssertionError('unexpected model call')):
            answer=reporting_agent.answer('outstanding_dues',{'customer_dues_inr':1234.5})
        self.assertIn('1,234.50',answer)

    def test_ledger_and_reporting(self):
        with tempfile.TemporaryDirectory() as tmp, patch.object(database, 'DB_PATH', Path(tmp) / 'ledger.db'):
            database.init_db()
            set_business('test-business')
            database.insert_transaction({'date':'2026-10-05','type':'sale','party':'Example','item':'Item','quantity':1,'amount':100,'payment_mode':'cash','status':'paid'})
            self.assertEqual(database.question_result('monthly_sales','2026-10')['sales_inr'], 100)
            self.assertEqual(len(database.ledger()), 1)
            set_business(None)

    def test_reconciliation_sample(self):
        with (ROOT/'data/sample_purchase_register.csv').open('rb') as a, (ROOT/'data/sample_gstr2b.csv').open('rb') as b:
            summary, rows = reconcile(a,b)
            self.assertGreater(len(rows), 0)
            self.assertIn('unmatched_invoices', summary)

    def test_voice_and_reporting_modules_import(self):
        self.assertIsNotNone(voice_agent)
        self.assertIsNotNone(reporting_agent)

if __name__ == '__main__':
    unittest.main()

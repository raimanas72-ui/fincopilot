import sqlite3
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch
import sys

import database
from services import advisor, advisor_tools
from services.business_context import set_business

ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'scripts'))
import retail_dataset_pipeline as pipeline


class RetailToolTests(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory();self.patch=patch.object(database,'DB_PATH',Path(self.tmp.name)/'ledger.db');self.patch.start()
        database.init_db();set_business('synthetic-a')
    def tearDown(self):
        set_business(None);self.patch.stop();self.tmp.cleanup()
    def add(self,kind,amount,party='Example',day='2026-10-01',credit=False):
        return database.insert_transaction({'date':day,'type':kind,'party':party,'item':'Item','quantity':1,'amount':amount,'payment_mode':'credit' if credit else 'cash','status':'unpaid' if credit else 'paid'})
    def run_tool(self,name,**kwargs):return advisor_tools.run('read_only_'+name,kwargs)
    def test_dues_unknown_zero_allocations_and_isolation(self):
        unknown=self.run_tool('dues',as_of='2026-10-31')
        self.assertIsNone(unknown['metrics']['outstanding_total_inr'])
        self.assertEqual(self.run_tool('dues',as_of='2026-10-31',records_complete=True)['metrics']['outstanding_total_inr'],'0.00')
        a=self.add('sale',100.10,credit=True);b=self.add('sale',50,credit=True);p=self.add('customer_payment',30.05)
        unknown=self.run_tool('dues',as_of='2026-10-31')
        self.assertEqual(unknown['missing_field'],'receipt_allocations')
        self.assertIsNone(unknown['open_invoices'][0]['outstanding_inr'])
        allocations=[{'sale_id':a,'payment_id':p,'amount':'30.05'}]
        result=self.run_tool('dues',allocations=allocations,as_of='2026-10-31')
        self.assertEqual(result['metrics']['outstanding_total_inr'],'120.05')
        self.assertEqual(set(result['source_transaction_ids']),{a,b,p})
        with self.assertRaises(ValueError):self.run_tool('dues',allocations=[{'sale_id':a,'payment_id':p,'amount':'30.06'}],as_of='2026-10-31')
        set_business('synthetic-b');foreign=self.add('sale',999,credit=True);set_business('synthetic-a')
        with self.assertRaises(ValueError):self.run_tool('dues',allocations=[{'sale_id':foreign,'payment_id':p,'amount':'1'}],as_of='2026-10-31')
        with self.assertRaises(ValueError):advisor_tools.run('read_only_dues',{'business_id':'synthetic-b'})
    def test_conversation_does_not_assume_zero_on_an_empty_ledger(self):
        state,reply=advisor.respond({},'How much do customers owe me?','2026-10','en')
        self.assertEqual(reply['facts']['missing_field'],'record_completeness')
        state,reply=advisor.respond(state,'yes','2026-10','en')
        self.assertEqual(reply['facts']['metrics']['outstanding_total_inr'],'0.00')
        self.assertIn('confirmed',reply['facts']['assumptions'][0].lower())
    def test_invoice_preview_ambiguity_overpayment_and_cross_account(self):
        first=self.add('sale',100,party='Mira',credit=True);second=self.add('sale',70,party='Mira',credit=True)
        response=self.run_tool('allocation',customer='Mira',payment_amount='40',as_of='2026-10-31')
        self.assertEqual(response['missing_field'],'selected_invoice');self.assertEqual(len(response['open_invoices']),2)
        preview=self.run_tool('allocation',customer='Mira',payment_amount='40',selected_invoice_id=first,as_of='2026-10-31')
        self.assertEqual(preview['metrics']['outstanding_after_inr'],'60.00')
        excess=self.run_tool('allocation',customer='Mira',payment_amount='80',selected_invoice_id=second,as_of='2026-10-31')
        self.assertEqual(excess['missing_field'],'excess_payment_allocation');self.assertEqual(excess['metrics']['excess_inr'],'10.00')
        set_business('synthetic-b');foreign=self.add('sale',10,party='Mira',credit=True);set_business('synthetic-a')
        with self.assertRaises(ValueError):self.run_tool('allocation',customer='Mira',payment_amount='1',selected_invoice_id=foreign,as_of='2026-10-31')
        self.assertEqual(len(database.ledger()),2)
    def test_sales_receipts_expenses_comparisons_and_zero_baseline(self):
        sale=self.add('sale',100,credit=True);payment=self.add('customer_payment',60);purchase=self.add('purchase',15)
        result=self.run_tool('sales_vs_cash',start='2026-10-01',end='2026-10-31')
        self.assertIsNone(result['metrics']['prior_receipts_inr'])
        result=self.run_tool('sales_vs_cash',start='2026-10-01',end='2026-10-31',prior_receipt_ids=[payment])
        self.assertEqual(result['metrics'],{'sales_inr':'100.00','prior_receipts_inr':'60.00','cash_movement_inr':'45.00'})
        with self.assertRaises(ValueError):self.run_tool('sales_vs_cash',start='2026-10-01',end='2026-10-31',prior_receipt_ids=[sale])
        self.add('expense',20);self.add('expense',12,day='2026-09-01')
        kw={'start':'2026-10-01','end':'2026-10-31','comparison_start':'2026-09-01','comparison_end':'2026-09-30'}
        self.assertEqual(self.run_tool('period_compare',**kw)['metrics']['percentage_change'],None)
        self.assertEqual(self.run_tool('expenses',**kw)['metrics']['change_inr'],'8.00')
        self.assertEqual(set(result['source_transaction_ids']),{sale,payment,purchase})
    def test_scenarios_profit_runway_and_duplicates(self):
        self.assertEqual(self.run_tool('affordability',cash='100',commitments='50',reserve='40',purchase='20')['metrics']['headroom_after_purchase_and_reserve_inr'],'-10.00')
        self.assertEqual(self.run_tool('discount',price='100',cost='95',discount_percent='10')['metrics']['contribution_before_other_costs_inr'],'-5.00')
        self.assertEqual(self.run_tool('late_receipts',opening_cash='100',expected_receipts='50',upcoming_payments='125')['metrics']['delayed_period_end_inr'],'-25.00')
        self.assertIsNone(self.run_tool('cash_runway',cash='100',weekly_outflow='0')['metrics']['runway_weeks_at_historic_outflow'])
        self.assertEqual(self.run_tool('cash_runway',cash='100',weekly_outflow='25')['metrics']['runway_weeks_at_historic_outflow'],'4.00')
        a=self.add('sale',100);b=self.add('sale',100);self.add('expense',20)
        args={'start':'2026-10-01','end':'2026-10-31'}
        self.assertEqual(self.run_tool('profit',**args)['missing_field'],'complete_cost_and_stock_records')
        self.assertEqual(self.run_tool('profit',cost_of_goods_sold='210',records_complete=True,**args)['metrics']['estimated_operating_result_inr'],'-30.00')
        self.assertTrue(self.run_tool('duplicates',transaction_ids=[a,b])['metrics']['possible_duplicate'])
        with self.assertRaises(ValueError):self.run_tool('duplicates',transaction_ids=[a,a])
    def test_supplier_due_requires_dates_and_rejects_foreign_ids(self):
        first=self.add('purchase',100,party='Supplier A',credit=True);second=self.add('purchase',40,party='Supplier B',credit=True)
        self.assertEqual(self.run_tool('supplier_due',as_of='2026-10-31')['missing_field'],'supplier_due_dates')
        facts=self.run_tool('supplier_due',as_of='2026-10-31',due_dates={str(first):'2026-10-05',str(second):'2026-11-01'})
        self.assertEqual(facts['metrics']['overdue_total_inr'],'100.00');self.assertEqual(facts['metrics']['oldest_overdue_supplier'],'Supplier A')
        set_business('synthetic-b');foreign=self.add('purchase',5,credit=True);set_business('synthetic-a')
        with self.assertRaises(ValueError):self.run_tool('supplier_due',as_of='2026-10-31',due_dates={str(foreign):'2026-10-10'})
    def test_conversation_invoice_followup_is_review_only(self):
        first=self.add('sale',100,party='Mira',credit=True);self.add('sale',70,party='Mira',credit=True)
        with database.connection() as conn: before=list(conn.execute('SELECT * FROM transactions ORDER BY id'))
        state,response=advisor.respond({},'Record a payment from Mira','2026-10','en')
        self.assertIn('Which sale transaction ID',response['text'])
        state,response=advisor.respond(state,str(first),'2026-10','en')
        self.assertIn('payment amount',response['text'])
        state,response=advisor.respond(state,'40','2026-10','en')
        self.assertIn('60.00',response['text']);self.assertIn('confirmation',response['text'])
        with database.connection() as conn:after=list(conn.execute('SELECT * FROM transactions ORDER BY id'))
        self.assertEqual([tuple(r) for r in before],[tuple(r) for r in after])
    def test_conversation_dues_receipts_runway_and_profit_followups(self):
        sale=self.add('sale',100,credit=True);payment=self.add('customer_payment',30);self.add('expense',5)
        with database.connection() as conn:before=[tuple(r) for r in conn.execute('SELECT * FROM transactions ORDER BY id')]
        state,reply=advisor.respond({},'How much do customers owe me?','2026-10','en')
        self.assertEqual(reply['facts']['missing_field'],'receipt_allocations')
        state,reply=advisor.respond(state,f'{payment}:{sale}:30','2026-10','en')
        self.assertEqual(reply['facts']['metrics']['outstanding_total_inr'],'70.00')
        state,reply=advisor.respond({},'Show sales and cash receipts','2026-10','en')
        self.assertEqual(reply['facts']['missing_field'],'prior_receipt_ids')
        state,reply=advisor.respond(state,str(payment),'2026-10','en')
        self.assertEqual(reply['facts']['metrics']['prior_receipts_inr'],'30.00')
        state,reply=advisor.respond({},'Estimate my cash runway','2026-10','en')
        self.assertIn('cash balance',reply['text'])
        state,reply=advisor.respond(state,'100','2026-10','en')
        state,reply=advisor.respond(state,'20','2026-10','en')
        self.assertEqual(reply['facts']['metrics']['runway_weeks_at_historic_outflow'],'5.00')
        state,reply=advisor.respond({},'What is my profit?','2026-10','en')
        state,reply=advisor.respond(state,'60','2026-10','en')
        state,reply=advisor.respond(state,'yes','2026-10','en')
        self.assertEqual(reply['facts']['metrics']['estimated_operating_result_inr'],'35.00')
        with database.connection() as conn:after=[tuple(r) for r in conn.execute('SELECT * FROM transactions ORDER BY id')]
        self.assertEqual(before,after)
    def test_multilingual_payment_prompts_keep_context(self):
        sale=self.add('sale',100,party='Mira',credit=True)
        state,reply=advisor.respond({},'Record a payment from Mira','2026-10','hi')
        self.assertIn('बिक्री',reply['text'])
        state,reply=advisor.respond(state,str(sale),'2026-10','kn')
        self.assertIn('ಮೊತ್ತ',reply['text'])
        state,reply=advisor.respond(state,'40','2026-10','en')
        self.assertEqual(reply['facts']['metrics']['outstanding_after_inr'],'60.00')
    def test_multiple_allocation_followups_keep_earlier_answers(self):
        first=self.add('sale',100,credit=True);second=self.add('sale',50,credit=True)
        p=self.add('customer_payment',20);q=self.add('customer_payment',10)
        state,reply=advisor.respond({},'How much do customers owe me?','2026-10','en')
        state,reply=advisor.respond(state,f'{p}:{first}:20','2026-10','en')
        self.assertEqual(reply['facts']['missing_field'],'receipt_allocations')
        state,reply=advisor.respond(state,f'{q}:{second}:10','2026-10','en')
        self.assertEqual(reply['facts']['metrics']['outstanding_total_inr'],'120.00')
        state,reply=advisor.respond(state,'How much do customers owe me?','2026-10','en')
        self.assertEqual(reply['facts']['metrics']['outstanding_total_inr'],'120.00')
        state,reply=advisor.respond(state,'Record a payment from Example','2026-10','en')
        self.assertEqual(reply['facts']['missing_field'],'selected_invoice')
        state,reply=advisor.respond(state,str(first),'2026-10','en')
        state,reply=advisor.respond(state,'10','2026-10','en')
        self.assertEqual(reply['facts']['metrics']['outstanding_after_inr'],'70.00')
    def test_cancel_and_change_topic_without_writes(self):
        self.add('sale',100,party='Mira',credit=True)
        state,reply=advisor.respond({},'Record a payment from Mira','2026-10','en')
        state,reply=advisor.respond(state,'cancel','2026-10','en')
        self.assertIsNone(state['payment_review']);self.assertIn('No transaction was saved',reply['text'])
        state,reply=advisor.respond(state,'Can I afford equipment?','2026-10','en')
        state,reply=advisor.respond(state,'1000','2026-10','en')
        state,reply=advisor.respond(state,'Estimate my cash runway','2026-10','en')
        self.assertEqual(state['retail_flow']['type'],'cash_runway')
        self.assertIn('cash balance',reply['text']);self.assertEqual(len(database.ledger()),1)
    def test_tools_require_authenticated_account(self):
        set_business(None)
        with self.assertRaises(PermissionError):self.run_tool('cash_runway',cash='0',weekly_outflow='0')
    def test_large_evidence_lists_are_bounded_without_changing_totals(self):
        rows=[{'id':i,'date':'2026-10-01','type':'sale','party':'Mira','item':'Item','quantity':1,'amount':'1.00','payment_mode':'credit','status':'unpaid'} for i in range(1,301)]
        with patch.object(advisor_tools,'_rows',return_value=rows):
            facts=self.run_tool('dues',as_of='2026-10-31')
            self.assertEqual(facts['metrics']['outstanding_total_inr'],'300.00')
            self.assertTrue(facts['source_transaction_ids_truncated']);self.assertEqual(facts['source_transaction_count'],300)
            self.assertTrue(facts['open_invoices_truncated']);self.assertEqual(len(facts['open_invoices']),250)
            preview=self.run_tool('allocation',customer='Mira',payment_amount='1',selected_invoice_id=300,as_of='2026-10-31')
            self.assertEqual(preview['metrics']['outstanding_after_inr'],'0.00');self.assertTrue(preview['open_invoices_truncated'])
    def test_dataset_family_representatives(self):
        rows=[r for split in pipeline.SPLITS for r in pipeline.read(pipeline.DERIVED,split)]
        for family in pipeline.CURRENT_MAPPING:
            row=next(r for r in rows if r['family']==family and r['language']=='en')
            for trace in row['tool_trace']:
                records=row['initial_records'] if trace['stage']=='initial' else row['transactions_and_facts']
                expected=pipeline.independent(family,records)
                outcome=pipeline.compare_current_tool(family,records,expected,trace['result'])
                self.assertIn(outcome,('metric_match','clarification_match','unknown_vs_recorded_zero'),(family,outcome))


if __name__=='__main__':unittest.main()

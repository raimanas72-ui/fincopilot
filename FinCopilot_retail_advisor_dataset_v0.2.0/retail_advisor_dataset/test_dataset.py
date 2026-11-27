"""Independent checks on the seed's key financial distinctions and split safety."""
import json
import re
import tempfile
import unittest
from decimal import Decimal
from pathlib import Path

from generate import CASES, LANGUAGES, build, fixture, solve, validate, write
from check import check


class DatasetTests(unittest.TestCase):
    def test_splits_and_locales(self):
        rows=build(); validate(rows)
        self.assertEqual(len(rows),5544)
        self.assertEqual(len({r['scenario_group'] for r in rows}),1848)
        self.assertEqual({r['language'] for r in rows},set(LANGUAGES))
        for split,n in [('train',2808),('validation',1368),('test',1368)]:
            self.assertEqual(len([r for r in rows if r['split']==split]),n)
        for group in {r['scenario_group'] for r in rows}:
            related=[r for r in rows if r['scenario_group']==group]
            self.assertEqual(len(related),3)
            self.assertEqual(len({r['split'] for r in related}),1)
        stems={split:{r['template_id'] for r in rows if r['split']==split} for split in ('train','validation','test')}
        self.assertFalse(stems['train'] & stems['validation'])
        self.assertFalse(stems['train'] & stems['test'])
        self.assertFalse(stems['validation'] & stems['test'])
        self.assertEqual(sum(r['source']=='authored_seed' for r in rows),144)
        self.assertEqual(sum(r['source']=='generated_from_authored_template' for r in rows),5400)

    def test_authored_seed_separate(self):
        rows=build(include_generated=False); validate(rows)
        self.assertEqual(len(rows),144)
        self.assertEqual(len({r['scenario_group'] for r in rows}),48)

    def test_sale_not_receipt(self):
        data=fixture('sales_vs_cash',[60000,24000,37000],'R005')
        metrics=solve('sales_vs_cash',data)['metrics']
        self.assertEqual(metrics['sales_inr'],'60000.00')
        self.assertEqual(metrics['prior_receipts_inr'],'24000.00')
        self.assertEqual(metrics['cash_movement_inr'],'-13000.00')

    def test_allocated_receipt_reduces_dues(self):
        data=fixture('dues',[12000,8500,4000],'R002')
        self.assertEqual(solve('dues',data)['metrics']['outstanding_total_inr'],'16500.00')

    def test_missing_history_is_not_claimed_zero(self):
        result=solve('dues',fixture('dues',[0,0,0],'R003'))
        self.assertEqual(result['metrics']['outstanding_total_inr'],'0.00')
        self.assertIn('No records does not prove customers owe nothing',result['limitations'])

    def test_cash_shortfall_and_zero_comparison(self):
        data=fixture('affordability',[23000,9000,3000,16000],'R011')
        self.assertEqual(solve('affordability',data)['metrics']['headroom_after_purchase_and_reserve_inr'],'-5000.00')
        self.assertIsNone(solve('period_compare',fixture('period_compare',[0,2500],'R024'))['metrics']['percentage_change'])

    def test_payment_requires_invoice_and_save_confirmation(self):
        incomplete=fixture('allocation',[6200,3500,2000,None],'R013')
        response=solve('allocation',incomplete)
        self.assertEqual(response['missing_field'],'selected_invoice')
        self.assertEqual(len(response['open_invoices']),2)
        self.assertEqual(response['open_invoices'][0]['party'],'Mira')
        completed=fixture('allocation',[3900,1900,1200,'INV-A'],'R014')
        self.assertEqual(solve('allocation',completed)['metrics']['outstanding_after_inr'],'2700.00')
        self.assertIn('Preview only: no payment saved without explicit confirmation',solve('allocation',completed)['limitations'])

    def test_discount_and_profit_missing_cost(self):
        self.assertEqual(solve('discount',fixture('discount',[780,900,25],'R019'))['metrics']['contribution_before_other_costs_inr'],'-105.00')
        self.assertEqual(solve('profit',fixture('profit',[50000,None,6000,False],'R030'))['action'],'clarify')

    def test_delayed_payments_and_runway(self):
        metrics=solve('late_receipts',fixture('late_receipts',[6000,15000,12000],'R033'))['metrics']
        self.assertEqual(metrics['on_time_period_end_inr'],'9000.00')
        self.assertEqual(metrics['delayed_period_end_inr'],'-6000.00')
        self.assertIsNone(solve('cash_runway',fixture('cash_runway',[5000,0],'R043'))['metrics']['runway_weeks_at_historic_outflow'])

    def test_duplicate_only_flags(self):
        possible=solve('duplicates',fixture('duplicates',[1500,1500,True],'R045'))
        self.assertTrue(possible['metrics']['possible_duplicate'])
        self.assertFalse(solve('duplicates',fixture('duplicates',[300,300,False],'R048'))['metrics']['possible_duplicate'])

    def test_reproducible_package_and_tamper_detection(self):
        with tempfile.TemporaryDirectory() as root:
            path=Path(root)
            manifest=write(path); check(path)
            self.assertEqual(manifest['unique_scenarios'],1848)
            self.assertEqual(manifest['authored_question_stems'],48)
            before={f.name:f.read_bytes() for f in path.iterdir()}
            write(path)
            self.assertEqual(before,{f.name:f.read_bytes() for f in path.iterdir()})
            target=path/'test.jsonl'; target.write_bytes(target.read_bytes()+b'\n')
            with self.assertRaisesRegex(ValueError,'Checksum failed'): check(path)

    def test_only_synthetic_read_only_no_business_id(self):
        for row in build():
            self.assertTrue(row['synthetic'])
            self.assertEqual(row['tool_inputs']['account_scope'],'CURRENT_AUTHENTICATED_ACCOUNT')
            self.assertTrue(row['tool_name'].startswith('read_only_'))
            self.assertNotIn('business_id',json.dumps(row).lower())

    def test_question_currency_matches_initial_source(self):
        for row in build():
            initial={Decimal(item['amount_inr']) for item in row['initial_records']}
            for number in re.findall(r'₹\s*([\d,]+(?:\.\d+)?)',row['turns'][0]['text']):
                self.assertIn(Decimal(number.replace(',','')),initial,row['id'])


if __name__=='__main__': unittest.main()

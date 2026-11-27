import copy
import json
import sys
import unittest
from decimal import Decimal
from pathlib import Path

ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'scripts'))
import retail_dataset_pipeline as pipeline


class RetailDatasetIntegrationTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.rows={s:pipeline.read(pipeline.DERIVED,s) for s in pipeline.SPLITS}

    def test_original_integrity_and_derived_group_splits(self):
        for root in (pipeline.SOURCE,pipeline.DERIVED):
            manifest=json.loads((root/'manifest.json').read_text(encoding='utf8'))
            for name,expected in manifest['sha256'].items():self.assertEqual(pipeline.digest(root/name),expected)
        groups={}
        for split,rows in self.rows.items():
            for row in rows:
                self.assertEqual(groups.setdefault(row['scenario_group'],split),split)
        self.assertEqual(len(groups),1848)

    def test_correction_changes_only_question_and_preserves_financial_data(self):
        for split in pipeline.SPLITS:
            original=pipeline.read(pipeline.SOURCE,split);derived=self.rows[split]
            for before,after in zip(original,derived):
                self.assertEqual(before['id'],after['id'])
                self.assertEqual(before['initial_records'],after['initial_records'])
                self.assertEqual(before['tool_trace'],after['tool_trace'])
                self.assertEqual(before['final_answer'],after['final_answer'])
                if before['template_id']!='dues-3':self.assertEqual(before,after)
                else:self.assertEqual(after['turns'][0]['text'],pipeline.CORRECTED[after['language']])

    def test_followup_facts_are_only_added_after_user_reply(self):
        row=next(r for r in self.rows['train'] if len(r['turns'])==4 and r['language']=='en')
        first,second=pipeline.convert_row(row)
        earlier=json.dumps(first['prompt'],ensure_ascii=False);later=json.dumps(second['prompt'],ensure_ascii=False)
        future=[r for r in row['transactions_and_facts'] if r['id'] not in row['initial_record_ids']]
        for record in future:
            self.assertNotIn(record['id'],earlier);self.assertIn(record['id'],later)
        self.assertNotIn('final_answer',earlier);self.assertNotIn('tool_results',earlier);self.assertNotIn('scenario_group',earlier)
        self.assertEqual(second['prompt'][-1]['role'],'user')
        self.assertEqual(second['prompt'][-2]['content'],row['turns'][1]['text'])
        bad=copy.deepcopy(row);bad['transactions_and_facts'][-1]['source']='unknown'
        with self.assertRaises(ValueError):pipeline.convert_row(bad)
        for split in pipeline.SPLITS:
            for row in self.rows[split]:
                if len(row['turns'])!=4:continue
                first,second=pipeline.convert_row(row)
                earlier=json.dumps(first['prompt'],ensure_ascii=False);later=json.dumps(second['prompt'],ensure_ascii=False)
                for record in row['transactions_and_facts']:
                    if record['id'] not in row['initial_record_ids']:
                        self.assertNotIn(record['id'],earlier);self.assertIn(record['id'],later)

    def test_sales_receipts_and_app_semantics(self):
        row=next(r for r in self.rows['test'] if r['family']=='sales_vs_cash' and r['language']=='en')
        expected=pipeline.independent(row['family'],row['initial_records'])
        self.assertEqual(Decimal(expected['cash_movement_inr']),Decimal(expected['prior_receipts_inr'])-Decimal(next(x['amount_inr'] for x in row['initial_records'] if x['kind']=='paid_purchase')))
        self.assertEqual(pipeline.compare_app_tool(row['family'],row['initial_records'],expected),'numeric_match_partial_semantics')
        allocation=next(r for r in self.rows['test'] if r['family']=='allocation')
        self.assertEqual(pipeline.mapping_info(allocation['tool_name'])['status'],'unsupported')
        excess=next(r for split in pipeline.SPLITS for r in self.rows[split] if r['family']=='allocation' and r['final_answer'].get('missing_field')=='excess_payment_allocation')
        self.assertEqual(pipeline.expected_clarification('allocation',excess['transactions_and_facts']),('excess_payment_allocation',excess['final_answer']['excess_inr']))
        allocated=next(r for r in self.rows['train'] if r['family']=='dues' and any(x['kind']=='allocated_customer_receipt' for x in r['initial_records']))
        self.assertEqual(pipeline.compare_app_tool('dues',allocated['initial_records'],pipeline.independent('dues',allocated['initial_records'])),'semantic_mismatch_invoice_allocation_or_completeness')
        empty=next(r for r in self.rows['validation'] if r['family']=='dues' and not r['initial_records'])
        self.assertIn('No records does not prove customers owe nothing',empty['final_answer']['limitations'])
        self.assertEqual(pipeline.compare_app_tool('dues',[],pipeline.independent('dues',[])),'semantic_mismatch_invoice_allocation_or_completeness')

    def test_missing_inputs_and_zero_baseline_are_not_guessed(self):
        row=next(r for r in self.rows['train'] if r['family']=='affordability' and r['tool_trace'][0]['result']['action']=='clarify')
        self.assertIsNone(pipeline.independent('affordability',row['initial_records']))
        self.assertEqual(pipeline.compare_app_tool('affordability',row['initial_records'],None),'missing_input_match')
        row=next(r for r in self.rows['validation'] if r['family']=='period_compare' and r['tool_trace'][0]['result']['metrics']['percentage_change'] is None)
        self.assertIsNone(pipeline.independent('period_compare',row['initial_records'])['percentage_change'])

    def test_profit_cost_and_delayed_scenario_are_not_silently_relabelled(self):
        self.assertEqual(pipeline.mapping_info('read_only_profit')['status'],'unsupported')
        self.assertEqual(pipeline.mapping_info('read_only_cash_runway')['status'],'unsupported')
        row=next(r for r in self.rows['test'] if r['family']=='late_receipts')
        expected=pipeline.independent('late_receipts',row['initial_records'])
        self.assertEqual(pipeline.compare_app_tool('late_receipts',row['initial_records'],expected),'numeric_match_partial_semantics')
        self.assertIn('scenario',row['final_answer']['limitations'][0].lower())


if __name__=='__main__':unittest.main()

import json
import unittest
from decimal import Decimal
from unittest.mock import patch

from scripts import retail_training_export as export
from services import advisor_tools


class TrainingExportTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        # Any attempted database connection is an error, including reads.
        with patch('sqlite3.connect', side_effect=AssertionError('database access forbidden')):
            cls.rows, cls.outputs, cls.fixtures, cls.quarantine, *_ = export.build()

    def test_complete_partition_and_group_split(self):
        ids = {r['id'] for _, r in self.rows}
        exported = {r['row_id'] for r in self.fixtures}
        quarantined = {r['row_id'] for r in self.quarantine}
        self.assertFalse(exported & quarantined)
        self.assertEqual(ids, exported | quarantined)
        groups = {}
        for _, row in self.rows:
            self.assertEqual(groups.setdefault(row['scenario_group'], row['split']), row['split'])

    def test_schema_scope_evidence_and_conversation_boundaries(self):
        fixtures = {r['row_id']:r for r in self.fixtures}
        for split, steps in self.outputs.items():
            for step in steps:
                self.assertEqual(step['split'], split)
                self.assertEqual([x['role'] for x in step['prompt'][:2]], ['system','user'])
                self.assertNotIn('business_id', json.dumps(step['prompt']))
                if step['stage'] == 'tool_request':
                    self.assertEqual(len(step['prompt']), 2)
                    self.assertIn(step['completion']['name'], advisor_tools.TOOLS)
                    self.assertNotIn('business_id', step['completion']['arguments'])
                    self.assertNotIn('final_answer', json.dumps(step['prompt']))
                    self.assertNotIn('tool_results', json.dumps(step['prompt']))
                else:
                    self.assertEqual([x['role'] for x in step['prompt']], ['system','user','assistant','tool'])
                    result=json.loads(step['prompt'][-1]['content'])
                    self.assertEqual(step['completion']['source_transaction_ids'],result['source_transaction_ids'])
                    self.assertLessEqual(set(result['source_transaction_ids']),set(fixtures[step['row_id']]['source_to_transaction_id'].values()))

    def test_independent_arithmetic_and_no_split_leakage(self):
        source = {r['id']:r for _,r in self.rows}
        seen_exact = {}; seen_normal = {}
        for fixture in self.fixtures:
            r=source[fixture['row_id']]; _,actual=export.execute(r,'first')
            self.assertEqual(actual['metrics'], export.p.independent(r['family'],r['initial_records']))
            self.assertTrue(all(Decimal(str(x['amount_inr']))>0 for x in r['initial_records']))
            q=r['turns'][0]['text']; key=(r['language'],q.casefold()); normal=(r['language'],export.norm(q))
            self.assertEqual(seen_exact.setdefault(key,r['split']),r['split'])
            self.assertEqual(seen_normal.setdefault(normal,r['split']),r['split'])

    def test_account_ids_rejected_and_quarantine_dates(self):
        with self.assertRaises(ValueError): advisor_tools.run('read_only_duplicates',{'business_id':'other'})
        from services import advisor_retail_tools
        with self.assertRaises(ValueError): advisor_retail_tools._lookup({1:{'id':1,'type':'sale'}},2,'sale')
        self.assertTrue(any('yesterday question contradicts record dates' in x['reasons'] for x in self.quarantine))
        self.assertTrue(any('zero-valued sale is not a valid app transaction' in x['reasons'] for x in self.quarantine))

if __name__ == '__main__': unittest.main()

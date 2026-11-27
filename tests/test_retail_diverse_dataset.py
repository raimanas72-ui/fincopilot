import copy
import json
import unittest
from unittest.mock import patch
from scripts import build_retail_diverse as d


class DiverseDatasetTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        with patch('sqlite3.connect',side_effect=AssertionError('database access forbidden')):
            cls.cases=[d.build_one(s,l) for s in d.SCENARIOS for l in d.LANG]
            d.validate(cls.cases)

    def case(self,ident):return next(c for c in self.cases if c['scenario_group']==ident and c['language']=='en')

    def test_group_split_and_held_out(self):
        self.assertEqual(len(self.cases),30)
        for spec in d.SCENARIOS:
            rows=[x for x in self.cases if x['scenario_group']==spec['id']]
            self.assertEqual({x['language'] for x in rows},set(d.LANG))
            self.assertEqual({x['split'] for x in rows},{spec['split']})
        self.assertEqual(sum(x['split']=='test' for x in self.cases),9)

    def test_missing_information_and_correction_not_exposed(self):
        case=self.case('D01');first=case['steps'][0]
        self.assertNotIn('8000',json.dumps(first['prompt']))
        self.assertNotIn('cash',first['completion']['arguments'])
        self.assertNotIn('reserve',first['completion']['arguments'])
        correction=self.case('D09');self.assertNotIn('20 percent',str(correction['steps'][0]['prompt']))
        self.assertIn('20.00',correction['steps'][-1]['completion']['text'])

    def test_tool_calculation_and_evidence_chain(self):
        case=self.case('D02');final=case['steps'][-1]['completion']
        self.assertEqual(final['source_transaction_ids'],[1,2]);self.assertIn('800.00',final['text'])
        dues=self.case('D03');self.assertIn('600.00',dues['steps'][-1]['completion']['text'])
        selection=self.case('D04');self.assertIn('500.00',selection['steps'][-1]['completion']['text'])
        self.assertEqual(selection['steps'][-1]['completion']['source_transaction_ids'],[1,2])
        zero=self.case('D08');self.assertIn('undefined',zero['steps'][1]['completion']['text'])

    def test_rejects_bad_tool_evidence_and_cross_split_group(self):
        bad=copy.deepcopy(self.cases);bad[0]['steps'][0]['completion']['name']='delete_transaction'
        with self.assertRaises(ValueError):d.validate(bad)
        bad=copy.deepcopy(self.cases);next(x for x in bad if x['scenario_group']=='D02')['steps'][-1]['completion']['source_transaction_ids']=[999]
        with self.assertRaises(ValueError):d.validate(bad)
        bad=copy.deepcopy(self.cases);bad[0]['split']='test'
        with self.assertRaises(ValueError):d.validate(bad)
        bad=copy.deepcopy(self.cases);bad[0]['steps'][-1]['prompt'].append({'role':'user','content':'future answer'})
        with self.assertRaises(ValueError):d.validate(bad)

    def test_quarantine_and_old_test_preserved(self):
        self.assertEqual(len(d.QUARANTINE),3)
        self.assertEqual(d.sha(d.prior.OUT/'test.jsonl'),'681d197ef8f8a18df077e2bd313ff793263d176aaaaa0bd52a59ece4c38b05e3')
        self.assertEqual(d.sha(d.OLD/'conversations.jsonl'),'8943b0e50418997e09586d5bb8a4add5ae9d2f5aa1df124983da1369f01891ae')

if __name__=='__main__':unittest.main()

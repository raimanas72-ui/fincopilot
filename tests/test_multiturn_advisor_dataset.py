import copy
import unittest
from decimal import Decimal
from unittest.mock import patch
from scripts import build_multiturn_advisor_dataset as data


class MultiturnDatasetTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        with patch('sqlite3.connect',side_effect=AssertionError('real or demo database access')):
            cls.cases=data.build()
            data.validate(cls.cases)

    def test_counts_groups_and_splits(self):
        self.assertEqual(len(self.cases),24)
        for spec in data.SPECS:
            variants=[c for c in self.cases if c['scenario_group']==spec[0]]
            self.assertEqual({c['language'] for c in variants},{'en','hi','kn'})
            self.assertEqual({c['split'] for c in variants},{spec[1]})
        self.assertFalse(any(c['split']=='test' for c in self.cases))

    def test_followup_is_not_in_initial_prompt(self):
        case=next(c for c in self.cases if c['family']=='affordability' and c['language']=='en')
        self.assertNotIn('1500.00',str(case['examples'][0]['prompt']))
        self.assertNotIn('reserve',case['examples'][0]['completion']['arguments'])
        bad=copy.deepcopy(self.cases)
        row=next(c for c in bad if c['family']=='affordability' and c['language']=='en')
        row['examples'][0]['completion']['arguments']['reserve']='1500.00'
        with self.assertRaises(ValueError):data.validate(bad)

    def test_tools_compute_correction_and_receipt_attribution(self):
        case=next(c for c in self.cases if c['scenario_group']=='MT-C01' and c['language']=='en')
        self.assertIn('1000.00',case['examples'][1]['completion']['text'])
        self.assertIn('-500.00',case['examples'][3]['completion']['text'])
        sales=next(c for c in self.cases if c['scenario_group']=='MT-S01' and c['language']=='en')
        self.assertIn('10000.00',sales['examples'][-1]['completion']['text'])
        self.assertIn('4000.00',sales['examples'][-1]['completion']['text'])
        self.assertIn('3000.00',sales['examples'][-1]['completion']['text'])
        self.assertEqual(sales['examples'][-1]['completion']['source_transaction_ids'],[1,2,3])

    def test_rejects_tampering_and_unknown_tools(self):
        bad=copy.deepcopy(self.cases)
        bad[0]['examples'][0]['completion']['name']='delete_transaction'
        with self.assertRaises((ValueError,KeyError)):data.validate(bad)
        bad=copy.deepcopy(self.cases)
        row=next(c for c in bad if c['family']=='sales_receipts')
        row['examples'][-1]['completion']['source_transaction_ids']=[999]
        with self.assertRaises(ValueError):data.validate(bad)
        bad=copy.deepcopy(self.cases)
        row=next(c for c in bad if c['family']=='correction')
        row['examples'][-1]['completion']['text']='Incorrect 999.00'
        with self.assertRaises(ValueError):data.validate(bad)

    def test_refusal_and_unchanged_existing_test(self):
        case=next(c for c in self.cases if c['family']=='unsupported')
        self.assertEqual(case['examples'][0]['completion']['type'],'refusal')
        self.assertEqual(case['examples'][1]['completion']['name'],'read_only_duplicates')
        self.assertEqual(data.sha(data.existing.OUT/'test.jsonl'),'681d197ef8f8a18df077e2bd313ff793263d176aaaaa0bd52a59ece4c38b05e3')

if __name__=='__main__':unittest.main()

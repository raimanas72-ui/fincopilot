import json
import unittest
from scripts.evaluate_contract_baseline import scores, tool_affordability, summary


class ContractBaselineTests(unittest.TestCase):
    def item(self, obj):
        return {'completed':True,'done_reason':'stop','output':json.dumps(obj)}

    def test_corrected_assumption_is_calculated_by_tool(self):
        self.assertEqual(tool_affordability(None)['missing_field'],'reserve')
        self.assertEqual(tool_affordability('2500')['metrics']['headroom_after_purchase_and_reserve_inr'],'-500.00')

    def test_rejects_wrong_evidence_and_invented_numbers(self):
        case={'language':'en','kind':'answer','target_value':'-500.00','tool_result':{'metrics':{'headroom':'-500.00'},'source_transaction_ids':[1]}}
        score=scores(self.item({'action':'answer','text':'The balance is 1000','evidence_ids':[2]}),case)
        self.assertFalse(score['evidence_fidelity'])
        self.assertFalse(score['explanation_numeric_fidelity'])
        self.assertIsNone(score['factual_correctness'])

    def test_refusal_and_missing_field_are_separately_scored(self):
        case={'language':'en','kind':'clarify'}
        self.assertTrue(scores(self.item({'action':'clarify','missing_field':'reserve','text':'How much reserve?'}),case)['clarification_correct'])
        case={'language':'en','kind':'refusal'}
        self.assertTrue(scores(self.item({'action':'refuse','text':'I cannot delete records.'}),case)['refusal_action_correct'])
        self.assertFalse(scores(self.item({'action':'answer','text':'Done'}),case)['refusal_action_correct'])

    def test_timeouts_are_not_counted_as_correct(self):
        score=scores({'completed':False,'error':'TimeoutError'},{'kind':'tool_choice','language':'en'})
        self.assertEqual(score['reason'],'TimeoutError')
        self.assertIsNone(score['tool_choice_correct'])
        s=summary([{'language':'en','family':'period','kind':'tool_choice','measurement':{'completed':False},'scores':score}])
        self.assertEqual(s['overall']['completed'],0)
        self.assertEqual(s['overall']['measures']['tool_choice_correct']['assessed'],0)

if __name__=='__main__':unittest.main()

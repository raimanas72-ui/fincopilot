import json
import sys
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'scripts'))
import evaluate_advisor_warm as evaluation
import evaluate_retail_dataset
from retail_dataset_pipeline import DERIVED,read
from agents import reporting_agent
from agents import orchestrator
from services import llm


class OllamaDiagnosticTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        rows=read(DERIVED,'test')
        cls.purchase=next(r for r in rows if r['scenario_group']=='R00012' and r['language']=='en')
        cls.dues=next(r for r in rows if r['scenario_group']=='R00004' and r['language']=='en')

    def test_initial_clarification_does_not_receive_future_reserve(self):
        initial,tool=evaluation.affordability(self.purchase,False)
        reserve=next(r for r in self.purchase['initial_records'] if r['kind']=='owner_reserve')
        self.assertNotIn(reserve['id'],json.dumps(initial))
        self.assertNotIn(reserve['id'],json.dumps(tool))
        self.assertEqual(tool['action'],'clarify');self.assertEqual(tool['missing_field'],'reserve')
        _,followup=evaluation.affordability(self.purchase,True)
        self.assertIn(reserve['id'],followup['evidence_ids'])
        self.assertEqual(followup['metrics'],self.purchase['final_answer']['metrics'])

    def test_dues_uses_current_synthetic_tool_calculation(self):
        tool=evaluation.synthetic_dues(self.dues)
        self.assertEqual(tool['metrics'],self.dues['final_answer']['metrics'])
        self.assertEqual(set(tool['evidence_ids']),set(self.dues['final_answer']['evidence_ids']))

    def test_scoring_rejects_wrong_facts_evidence_and_truncation(self):
        tool={'action':'answer','metrics':{'outstanding_total_inr':'100.00'},'evidence_ids':['SYN-1']}
        def item(output,reason='stop'):
            return {'completed':True,'done_reason':reason,'output':json.dumps(output)}
        good={'action':'answer','metrics':{'outstanding_total_inr':'100'},'evidence_ids':['SYN-1'],'text':'Recorded total.'}
        self.assertTrue(evaluation.grade(item(good),tool,'en')['automatic_checks_pass'])
        wrong={**good,'metrics':{'outstanding_total_inr':'101'}}
        self.assertFalse(evaluation.grade(item(wrong),tool,'en')['automatic_checks_pass'])
        wrong={**good,'evidence_ids':['invented']}
        self.assertFalse(evaluation.grade(item(wrong),tool,'en')['automatic_checks_pass'])
        self.assertEqual(evaluation.grade(item(good,'length'),tool,'en')['reason'],'output_token_limit')
        self.assertEqual(evaluation.grade({'completed':False},tool,'en')['reason'],'request_failed')

    def test_reporting_has_no_second_model_request(self):
        with patch.object(reporting_agent,'phrase',side_effect=AssertionError('unexpected LLM call')):
            answer=reporting_agent.answer('outstanding_dues',{'customer_dues_inr':200})
        self.assertIn('200.00',answer)

    def test_legacy_question_uses_one_classifier_call_not_a_second_rewrite(self):
        facts={'expenses_inr':200,'top_expense_categories':[],'month':'2026-10'}
        with patch.object(llm,'ask_json',return_value={'intent':'monthly_expenses'}) as model, \
             patch.object(orchestrator,'question_result',return_value=facts), patch.object(orchestrator,'audit'):
            answer=orchestrator.question('How much did I spend?','2026-10')
        self.assertEqual(model.call_count,1)
        self.assertIn('200.00',answer['answer'])

    def test_explicit_dues_question_needs_no_model_call(self):
        with patch.object(llm,'ask_json',side_effect=AssertionError('unexpected model call')), \
             patch.object(orchestrator,'question_result',return_value={'customer_dues_inr':200}), patch.object(orchestrator,'audit'):
            answer=orchestrator.question('How much do customers owe me?','2026-10')
        self.assertEqual(answer['intent'],'outstanding_dues')

    def test_existing_evaluation_report_is_not_overwritten(self):
        with tempfile.TemporaryDirectory() as tmp:
            path=Path(tmp)/'previous.json';path.write_text('preserve me',encoding='utf-8')
            with patch.object(sys,'argv',['evaluate_retail_dataset.py','--output',str(path)]):
                with self.assertRaises(SystemExit):evaluate_retail_dataset.main()
            self.assertEqual(path.read_text(encoding='utf-8'),'preserve me')


if __name__=='__main__':unittest.main()

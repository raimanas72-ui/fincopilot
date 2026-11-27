import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

import database
from agents import orchestrator
from services import llm, localized_answers
from services.business_context import set_business


class ReceivablesIntentTests(unittest.TestCase):
    def test_multilingual_total_and_ranking(self):
        cases = [
            ('How much do customers owe me?', 'outstanding_dues'),
            ('What is the total outstanding balance from customers?', 'outstanding_dues'),
            ('Which customers owe me the most?', 'receivables_top'),
            ('ग्राहकों पर कुल कितना बकाया है?', 'outstanding_dues'),
            ('कौन से ग्राहकों पर सबसे अधिक बकाया है?', 'receivables_top'),
            ('ಗ್ರಾಹಕರು ಒಟ್ಟು ಎಷ್ಟು ಬಾಕಿ ನೀಡಬೇಕಿದೆ?', 'outstanding_dues'),
            ('ಯಾವ ಗ್ರಾಹಕರು ಅತಿ ಹೆಚ್ಚು ಬಾಕಿ ನೀಡಬೇಕಿದೆ?', 'receivables_top'),
        ]
        with patch.object(llm, 'ask_json', side_effect=AssertionError('explicit question should not depend on the model')):
            for question, expected in cases:
                with self.subTest(question=question):
                    self.assertEqual(llm.classify(question), expected)

    def test_ambiguous_question_still_uses_model(self):
        with patch.object(llm, 'ask_json', return_value={'intent': 'monthly_sales'}) as model:
            self.assertEqual(llm.classify('How were sales?'), 'monthly_sales')
            model.assert_called_once()

    def test_total_uses_account_scoped_calculation(self):
        with tempfile.TemporaryDirectory() as tmp, patch.object(database, 'DB_PATH', Path(tmp) / 'test.db'):
            database.init_db()
            def sale(business, amount):
                set_business(business)
                database.insert_transaction({'date': '2026-10-01', 'type': 'sale', 'party': 'Example',
                    'item': 'Item', 'quantity': 1, 'amount': amount, 'payment_mode': 'credit', 'status': 'unpaid'})
            try:
                sale('first', 120)
                sale('second', 900)
                set_business('first')
                with patch('agents.reporting_agent.phrase', side_effect=lambda text: text), patch.object(orchestrator, 'audit'):
                    result = orchestrator.question('How much do customers owe me?', '2026-10')
                self.assertEqual(result['intent'], 'outstanding_dues')
                self.assertEqual(result['result']['customer_dues_inr'], 120)
            finally:
                set_business(None)

    def test_topics_are_readable_in_each_language(self):
        for language in ('en', 'hi', 'kn'):
            for intent in llm.INTENTS:
                with self.subTest(language=language, intent=intent):
                    self.assertNotEqual(localized_answers.topic_label(intent, language), intent)


if __name__ == '__main__':
    unittest.main()

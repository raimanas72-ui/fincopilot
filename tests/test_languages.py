import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch
import database
from services import auth, localization, localized_answers

class LanguageTests(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory()
        self.patch=patch.object(database,'DB_PATH',Path(self.tmp.name)/'test.db')
        self.patch.start()
        database.init_db(); auth.migrate()
    def tearDown(self):
        self.patch.stop(); self.tmp.cleanup()
    def test_signup_login_and_migration_repeat(self):
        a=auth.signup('A','a@example.com','password 12345','A shop','Retail','Kannada')
        b=auth.signup('B','b@example.com','password 12345','B shop','Retail','Hindi')
        self.assertEqual(auth.login('a@example.com','password 12345')['language_code'],'kn')
        localization.migrate()
        with database.connection() as db:
            db.execute("UPDATE accounts SET language=?,language_code=? WHERE id=?",('English','en',a))
        self.assertEqual(auth.login('b@example.com','password 12345')['language_code'],'hi')
        self.assertTrue(list(Path(self.tmp.name).glob('*before_language_*.db')))
    def test_keys_and_fallback(self):
        expected=set(localization.STRINGS['en'])
        for lang in ('hi','kn'):
            self.assertEqual(expected,set(localization.STRINGS[lang]))
            self.assertTrue(all(localization.STRINGS[lang].values()))
        self.assertEqual(set(localization.PAGE_COPY['en']),set(localization.PAGE_COPY['hi']))
        self.assertEqual(set(localization.PAGE_COPY['en']),set(localization.PAGE_COPY['kn']))
        self.assertEqual(set(localization.GST_UI['en']),set(localization.GST_UI['hi']))
        self.assertEqual(set(localization.GST_UI['en']),set(localization.GST_UI['kn']))
        self.assertEqual(localization.code(None),'en')
        self.assertEqual(localization.missing_keys(['unknown_key'], 'kn'), ['unknown_key'])
        self.assertEqual(localization.missing_keys(expected, 'kn'), [])
    def test_answer_evidence_and_override(self):
        facts={'month':'2026-10','sales_inr':123456.78}
        for lang in ('hi','kn'):
            answer, used=localized_answers.render('monthly_sales',facts,'original',lang)
            self.assertEqual(used,lang); self.assertIn('₹1,23,456.78',answer);self.assertIn('2026-10',answer)
        fallback, used = localized_answers.render('unsupported',{},'original','hi')
        self.assertEqual(used,'hi')
        self.assertNotIn('original',fallback)
        self.assertEqual(localized_answers.requested_language('Explain this in Hindi'),'hi')
    def test_unavailable_language_never_calls_english_voice(self):
        from services import audio_player
        with patch.object(audio_player,'voice_identity',side_effect=ImportError('not installed')), patch.object(audio_player.st,'info') as notice, patch.object(audio_player,'speak') as speak:
            for lang in ('hi','kn'):
                audio_player.speech_player('Test text','test',language=lang)
            self.assertEqual(notice.call_count,2)
            speak.assert_not_called()
    def test_structured_receivables_and_briefing_summaries(self):
        for lang in ('hi','kn'):
            answer, used = localized_answers.render('receivables_top', {'customers':[{'customer':'Example','outstanding_balance':1234.50,'transaction_ids':[42]}]}, 'English', lang)
            self.assertEqual(used,lang)
            self.assertIn('Example',answer)
            self.assertIn('₹1,234.50',answer)
            answer, used = localized_answers.render('gstr2b_reconciliation_status', {'unmatched_invoices':3}, 'English', lang)
            self.assertEqual(used,lang)
            self.assertIn('3',answer)
            answer, used = localized_answers.render('daily_briefing', {'alerts':[]}, 'English', lang)
            self.assertEqual(used,lang)
            self.assertIn('0',answer)
    def test_readback_keeps_name_amount_and_date(self):
        record={'type':'sale','party':'Example','amount':1234.50,'payment_mode':'cash','date':'2026-10-12'}
        for lang in ('hi','kn'):
            answer=localized_answers.readback(record,lang)
            for fragment in ('Example','₹1,234.50','2026-10-12'): self.assertIn(fragment,answer)

if __name__=='__main__': unittest.main()

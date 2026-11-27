import unittest,re,io,wave
from unittest.mock import patch
import pandas as pd
from services import locale_runtime as loc
from services.speech_normalization import normalize
from services.text_to_speech import speak,voice_identity
class LocalisationTests(unittest.TestCase):
 def test_catalog_placeholders_match(self):
  for key,values in loc.catalog().items():
   expected=set(re.findall(r'\{\w+\}',key))
   for lang in ('hi','kn'):
    self.assertTrue(values[lang],(key,lang));self.assertEqual(expected,set(re.findall(r'\{\w+\}',values[lang])),(key,lang))
 def test_table_display_never_mutates_source(self):
  df=pd.DataFrame([{'party':'Demo','amount':1234.5,'type':'sale','status':'paid'}]);original=df.copy(deep=True)
  with patch.object(loc,'language',return_value='kn'): translated=loc.display_frame(df)
  pd.testing.assert_frame_equal(df,original);self.assertIn('ಮೊತ್ತ',translated.columns)
 def test_alert_evidence_preserved(self):
  raw={'category':'Cash outlook','what':'unused','why':'Delayed receipts can reduce cash available for upcoming payments.','next_action':'Review upcoming spending and follow up on expected customer receipts.','sources':{'ids':[7]},'translation':{'what':{'key':'Projected cash falls to ₹{v0} in the week of {v1}.','values':{'v0':'-10.50','v1':'2026-11-26'}}}}
  for lang in ('hi','kn'):
   out=loc.translated_alert(raw,lang);self.assertEqual(out['sources'],raw['sources']);self.assertIn('₹-10.50',out['what']);self.assertIn('2026-11-26',out['what'])
  self.assertEqual(raw['what'],'unused')
 def test_native_speech_never_calls_english(self):
  with patch('services.text_to_speech._english_speak',side_effect=AssertionError('wrong voice')):
   for lang,text in [('hi','राशि ₹1,234.50'),('kn','ಮೊತ್ತ ₹1,234.50')]:
    audio=speak(text,lang)
    with wave.open(io.BytesIO(audio)) as w:self.assertGreater(w.getnframes(),100);self.assertEqual(w.getnchannels(),1)
 def test_invalid_language_rejected(self):
  with self.assertRaises(ValueError):speak('text','xx')
 def test_currency_and_dates(self):
  self.assertIn('1 लाख',normalize('₹1,23,456.78','hi'));self.assertIn('78 पैसे',normalize('₹1,23,456.78','hi'))
  self.assertIn('ನವೆಂಬರ್ 2026',normalize('2026-11-26','kn'));self.assertIn('2026-99-99',normalize('2026-99-99','hi'))
 def test_negative_currency(self):
  self.assertIn('ऋणात्मक',normalize('-₹1,234.50','hi'))
  self.assertIn('ಋಣಾತ್ಮಕ',normalize('₹-1234.50','kn'))
 def test_reminder_amount_and_party(self):
  for lang in ('hi','kn'):
   text=loc.reminder_text({'customer':'Demo Shop','outstanding_balance':1234.5},lang);self.assertIn('Demo Shop',text);self.assertIn('₹1,234.50',text)
if __name__=='__main__':unittest.main()

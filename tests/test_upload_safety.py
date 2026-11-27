import io
import tempfile
import threading
import unittest
import wave
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from unittest.mock import patch

import pandas as pd
import database
from agents import gst_agent
from ingestion import import_csv
from services import auth, gst_store, locale_runtime
from services.business_context import set_business
from services.gst_import import preview_csv
from services.speech_to_text import transcribe
from utils.matching import normalize_csv, reconcile
from utils.upload_safety import MAX_CSV_BYTES, MAX_AUDIO_BYTES, csv_rows, checked_audio, safe_csv_bytes
from utils.validation import REQUIRED

ROOT=Path(__file__).resolve().parents[1]
HEADER=','.join(REQUIRED)+'\n'
ROW='2026-10-01,sale,Shop,Item,1,10.00,cash,paid\n'

def wav(seconds):
    f=io.BytesIO()
    with wave.open(f,'wb') as out:
        out.setnchannels(1);out.setsampwidth(2);out.setframerate(8000);out.writeframes(b'\0\0'*(seconds*8000))
    return f.getvalue()


class UploadValidationTests(unittest.TestCase):
    def test_csv_boundaries_and_headers(self):
        csv_rows((HEADER+ROW*1000).encode(),REQUIRED)
        with self.assertRaisesRegex(ValueError,'CSV row 1002'):csv_rows((HEADER+ROW*1001).encode(),REQUIRED)
        with self.assertRaisesRegex(ValueError,'2 MiB'):csv_rows(b'x'*(MAX_CSV_BYTES+1),REQUIRED)
        with self.assertRaisesRegex(ValueError,'UTF-8'):csv_rows(b'\xff',REQUIRED)
        with self.assertRaisesRegex(ValueError,'duplicate'):csv_rows((HEADER.rstrip()+',date\n'+ROW).encode(),REQUIRED)
        with self.assertRaisesRegex(ValueError,'missing'):csv_rows(b'date,type\n2026-01-01,sale\n',REQUIRED)
        with self.assertRaisesRegex(ValueError,'unexpected'):csv_rows((HEADER.rstrip()+',extra\n'+ROW.rstrip()+',x\n').encode(),REQUIRED)
        with self.assertRaisesRegex(ValueError,'CSV row 2.*256'):csv_rows((HEADER+ROW.replace('Shop','x'*257)).encode(),REQUIRED)
        with self.assertRaisesRegex(ValueError,'CSV row 2'):csv_rows((HEADER+'"unterminated\n').encode(),REQUIRED)

    def test_invoice_and_reconciliation_validation(self):
        source=(ROOT/'data/gst/DEMO_ONLY_purchase_invoices.csv').read_bytes()
        self.assertTrue(preview_csv(source)['structurally_valid'])
        self.assertFalse(preview_csv(source.replace(b'2026-10-05',b'2026-02-31'))['structurally_valid'])
        self.assertFalse(preview_csv(source.replace(b'Fictional item',b'x'*257))['structurally_valid'])
        self.assertFalse(preview_csv(b'\xff')['structurally_valid'])
        self.assertFalse(preview_csv(b'x'*(MAX_CSV_BYTES+1))['structurally_valid'])
        lines=source.splitlines(keepends=True)
        self.assertFalse(preview_csv(lines[0]+lines[1]*1001)['structurally_valid'])
        invoice=b'supplier_gstin,invoice_no,invoice_date,taxable_value,tax_amount\n29ABCDE0001F1Z5,INV-1,2026-02-31,10,1\n'
        with self.assertRaisesRegex(ValueError,'row 2'):normalize_csv(invoice)
        with self.assertRaisesRegex(ValueError,'row 2'):normalize_csv(invoice.replace(b'2026-02-31,10,1',b'2026-02-01,1.234,1'))
        with patch('utils.matching.MAX_FUZZY_COMPARISONS',1):
            header=b'supplier_gstin,invoice_no,invoice_date,taxable_value,tax_amount\n'
            left=header+b'29ABCDE0001F1Z5,INV1,2026-10-01,10,1\n29ABCDE0001F1Z5,INV2,2026-10-01,10,1\n'
            right=header+b'29ABCDE0001F1Z5,ABC1,2026-10-01,10,1\n29ABCDE0001F1Z5,ABC2,2026-10-01,10,1\n'
            with self.assertRaisesRegex(ValueError,'fuzzy comparisons'):reconcile(left,right)

    def test_audio_limits_before_model_loading(self):
        self.assertTrue(checked_audio(wav(60)))
        with self.assertRaisesRegex(ValueError,'60 seconds'):checked_audio(wav(61))
        with self.assertRaisesRegex(ValueError,'8 MiB'):checked_audio(b'x'*(MAX_AUDIO_BYTES+1))
        with self.assertRaisesRegex(ValueError,'valid WAV'):checked_audio(b'not wav')
        with patch('services.speech_to_text.get_model',side_effect=AssertionError('model should not load')):
            with self.assertRaises(ValueError):transcribe(io.BytesIO(wav(61)))

    def test_formula_safe_export_preserves_original_values(self):
        original=pd.DataFrame({'name':['=1+1','  +cmd','\t@attack','-3','Safe',-4]})
        data=safe_csv_bytes(original).decode('utf8')
        self.assertEqual(original.iloc[0,0],'=1+1')
        result=pd.read_csv(io.StringIO(data),dtype=str,keep_default_na=False)
        self.assertEqual(result['name'].tolist(),["'=1+1","'  +cmd","'\t@attack","'-3",'Safe','-4'])

    def test_limit_messages_are_localized(self):
        for lang in ('en','hi','kn'):
            with patch.object(locale_runtime,'language',return_value=lang):
                out=locale_runtime.error_text('CSV row 12: A field exceeds 256 characters.')
                self.assertIn('12',out);self.assertIn('256',out)
                self.assertNotEqual(out,'Unable to complete this action. Check your inputs or contact support.')
                self.assertTrue(locale_runtime.error_text('Audio exceeds 60 seconds.'))
                self.assertIn('12',locale_runtime.error_text('CSV row 12: date must be YYYY-MM-DD'))
                self.assertIn('12',locale_runtime.error_text('Invoice CSV row 12: amount must be a non-negative number with at most two decimal places'))
                self.assertTrue(locale_runtime.error_text('CSV contains duplicate column names.'))
                if lang=='hi':self.assertRegex(out,r'[\u0900-\u097f]')
                if lang=='kn':self.assertRegex(out,r'[\u0c80-\u0cff]')


class AtomicImportTests(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory();self.db_patch=patch.object(database,'DB_PATH',Path(self.tmp.name)/'test.db');self.db_patch.start()
        database.init_db();auth.migrate()
        self.a=auth.signup('A','a@example.test','synthetic password 123','Shop A','Retail','English')
        self.b=auth.signup('B','b@example.test','synthetic password 456','Shop B','Retail','English')
        set_business(self.a)
    def tearDown(self):set_business(None);self.db_patch.stop();self.tmp.cleanup()

    def test_duplicate_is_per_account_and_invalid_batch_is_atomic(self):
        data=(HEADER+ROW).encode();self.assertEqual(import_csv(io.BytesIO(data)),1)
        with self.assertRaisesRegex(ValueError,'already imported'):import_csv(io.BytesIO(data))
        with self.assertRaisesRegex(ValueError,'already imported'):import_csv(io.BytesIO(b'\xef\xbb\xbf'+data.replace(b'\n',b'\r\n')))
        with self.assertRaisesRegex(ValueError,'row 3'):import_csv(io.BytesIO((HEADER+ROW+ROW.replace('10.00','bad')).encode()))
        with self.assertRaisesRegex(ValueError,'row 2'):import_csv(io.BytesIO((HEADER+ROW.replace('2026-10-01','2026-10-01junk')).encode()))
        self.assertEqual(len(database.ledger()),1)
        set_business(self.b);self.assertEqual(import_csv(io.BytesIO(data)),1);self.assertEqual(len(database.ledger()),1)

    def test_interrupted_import_rolls_back_rows_and_fingerprint(self):
        with database.connection() as db:
            db.execute("CREATE TRIGGER fail_second BEFORE INSERT ON transactions WHEN NEW.party='Stop' BEGIN SELECT RAISE(ABORT,'interrupted'); END")
        with self.assertRaises(Exception):import_csv(io.BytesIO((HEADER+ROW+ROW.replace('Shop','Stop')).encode()))
        self.assertTrue(database.ledger().empty)
        with database.connection() as db:self.assertEqual(db.execute("SELECT COUNT(*) FROM audit_log WHERE action='csv_import_fingerprint'").fetchone()[0],0)

    def test_formula_like_ledger_value_is_unchanged_in_database(self):
        import_csv(io.BytesIO((HEADER+ROW.replace('Shop','=2+2')).encode()))
        ledger=database.ledger();self.assertEqual(ledger.iloc[0]['party'],'=2+2')
        exported=safe_csv_bytes(ledger).decode('utf8')
        self.assertIn("'=2+2",exported)
        self.assertEqual(database.ledger().iloc[0]['party'],'=2+2')

    def test_concurrent_duplicate_imports_save_once(self):
        barrier=threading.Barrier(2);data=(HEADER+ROW).encode()
        def run():
            set_business(self.a);barrier.wait(timeout=5)
            try:return import_csv(io.BytesIO(data))
            except ValueError:return 'duplicate'
            finally:set_business(None)
        with ThreadPoolExecutor(max_workers=2) as pool:results=list(pool.map(lambda _:run(),range(2)))
        self.assertCountEqual(results,[1,'duplicate']);self.assertEqual(len(database.ledger()),1)

    def test_reconciliation_duplicate_and_account_isolation(self):
        left=(ROOT/'data/sample_purchase_register.csv').read_bytes();right=(ROOT/'data/sample_gstr2b.csv').read_bytes()
        gst_agent.run(left,right)
        with self.assertRaisesRegex(ValueError,'already saved'):gst_agent.run(left,right)
        set_business(self.b);gst_agent.run(left,right)
        with database.connection() as db:
            self.assertEqual(db.execute('SELECT COUNT(*) FROM reconciliation_runs').fetchone()[0],2)

    def test_concurrent_reconciliation_and_interruption_are_atomic(self):
        left=(ROOT/'data/sample_purchase_register.csv').read_bytes();right=(ROOT/'data/sample_gstr2b.csv').read_bytes()
        with database.connection() as db:
            db.execute("CREATE TRIGGER reject_reconciliation BEFORE INSERT ON audit_log WHEN NEW.action='reconciliation_fingerprint' BEGIN SELECT RAISE(ABORT,'interrupted'); END")
        with self.assertRaises(Exception):gst_agent.run(left,right)
        with database.connection() as db:
            self.assertEqual(db.execute('SELECT COUNT(*) FROM reconciliation_runs').fetchone()[0],0)
            db.execute('DROP TRIGGER reject_reconciliation')
        barrier=threading.Barrier(2)
        def run():
            set_business(self.a);barrier.wait(timeout=5)
            try:gst_agent.run(left,right);return 'saved'
            except ValueError:return 'duplicate'
            finally:set_business(None)
        with ThreadPoolExecutor(max_workers=2) as pool:results=list(pool.map(lambda _:run(),range(2)))
        self.assertCountEqual(results,['saved','duplicate'])
        with database.connection() as db:self.assertEqual(db.execute('SELECT COUNT(*) FROM reconciliation_runs').fetchone()[0],1)

    def test_concurrent_reviewed_invoice_import_saves_once(self):
        gst_store.initialize();gst_store.save_profile(self.a,'29ABCDE9999F1Z5','Fictional','29')
        data=(ROOT/'data/gst/DEMO_ONLY_purchase_invoices.csv').read_bytes();barrier=threading.Barrier(2)
        def run():
            set_business(self.a);barrier.wait(timeout=5)
            try:return gst_store.save_reviewed(data,self.a,'demo.csv',True)
            except ValueError:return 'duplicate'
            finally:set_business(None)
        with ThreadPoolExecutor(max_workers=2) as pool:results=list(pool.map(lambda _:run(),range(2)))
        self.assertCountEqual(results,[1,'duplicate']);self.assertEqual(len(gst_store.invoices(self.a)),1)
        set_business(self.b)
        with self.assertRaises(PermissionError):gst_store.save_reviewed(data,self.a,'demo.csv',True)

if __name__=='__main__':unittest.main()

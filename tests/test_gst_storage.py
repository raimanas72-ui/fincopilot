import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch
import database
from services import gst_store
from services.business_context import set_business

ROOT = Path(__file__).resolve().parents[1]

class GSTStorageTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.patch = patch.object(database, 'DB_PATH', Path(self.temp.name) / 'test.db')
        self.patch.start()
        set_business('demo')
        gst_store.initialize()
        gst_store.save_profile('demo', '29ABCDE9999F1Z5', 'Fictional business', '29')
        self.data = (ROOT / 'data/gst/DEMO_ONLY_purchase_invoices.csv').read_bytes()

    def tearDown(self):
        set_business(None)
        self.patch.stop()
        self.temp.cleanup()

    def test_reviewed_save_and_duplicate(self):
        self.assertEqual(gst_store.save_reviewed(self.data, 'demo', 'demo.csv', True), 1)
        docs = gst_store.invoices('demo')
        self.assertEqual(len(docs), 1)
        self.assertEqual(docs[0]['demo'], 1)
        self.assertEqual(docs[0]['source_rows'], '[2]')
        self.assertEqual(len(gst_store.lines(docs[0]['id'], 'demo')), 1)
        with self.assertRaises(ValueError):
            gst_store.save_reviewed(self.data, 'demo', 'again.csv', True)
        self.assertEqual(len(gst_store.invoices('demo')), 1)

    def test_wrong_owner_and_invalid_batch_do_not_save(self):
        set_business('other')
        gst_store.save_profile('other', '29ABCDE1111F1Z5', 'Other', '29')
        with self.assertRaises(ValueError):
            gst_store.save_reviewed(self.data, 'other', 'demo.csv')
        set_business('demo')
        broken = self.data.replace(b'1180.00', b'1180.01')
        with self.assertRaises(ValueError):
            gst_store.save_reviewed(broken, 'demo', 'invalid.csv')
        self.assertEqual(gst_store.invoices('demo'), [])
        with self.assertRaises(PermissionError): gst_store.invoices('other')

    def test_constraint_failure_rolls_back_all_invoices_and_batch(self):
        lines = self.data.decode('utf-8-sig').splitlines()
        second = lines[1].replace('DEMO-001', 'demo-001')
        payload = ('\n'.join([*lines, second]) + '\n').encode('utf-8')
        with self.assertRaises(ValueError):
            gst_store.save_reviewed(payload, 'demo', 'duplicate-case.csv', True)
        self.assertEqual(gst_store.invoices('demo'), [])
        with database.connection() as db:
            self.assertEqual(db.execute('SELECT COUNT(*) FROM gst_import_batches').fetchone()[0], 0)

    def test_expired_session_before_commit_rolls_back_entire_batch(self):
        with patch.object(gst_store,'require_owner',side_effect=[None,None,None,PermissionError('expired')]):
            with self.assertRaises(PermissionError):gst_store.save_reviewed(self.data,'demo','demo.csv',True)
        self.assertEqual(gst_store.invoices('demo'),[])
        with database.connection() as db:
            self.assertEqual(db.execute('SELECT COUNT(*) FROM gst_import_batches').fetchone()[0],0)
    def test_profile_gstin_locked_after_import(self):
        gst_store.save_reviewed(self.data, 'demo', 'demo.csv', True)
        with self.assertRaises(ValueError):
            gst_store.save_profile('demo', '29ABCDE2222F1Z5', 'Changed', '29')

if __name__ == '__main__':
    unittest.main()

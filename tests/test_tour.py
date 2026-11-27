import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch
import database
from services import auth, tour_store
from services.business_context import set_business
from services.tour_copy import COPY, PAGES

class TourTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.patch = patch.object(database,'DB_PATH',Path(self.tmp.name)/'test.db')
        self.patch.start()
        database.init_db()
        auth.migrate()
        self.a = auth.signup('A','a@example.com','password 12345','A','Retail','Hindi')
        self.b = auth.signup('B','b@example.com','password 12345','B','Retail','Kannada')
    def tearDown(self):
        set_business(None)
        self.patch.stop()
        self.tmp.cleanup()
    def test_independent_progress_and_invalid_steps(self):
        set_business(self.a)
        self.assertEqual(tour_store.progress()['status'],'not_started')
        tour_store.update('in_progress','voice')
        with self.assertRaises(ValueError): tour_store.update('completed','missing')
        set_business(self.b)
        self.assertEqual(tour_store.progress()['status'],'not_started')
        tour_store.update('skipped','dashboard')
        set_business(self.a)
        self.assertEqual(tour_store.progress()['step_id'],'voice')
        tour_store.update('completed','settings')
        tour_store.migrate()
        self.assertEqual(tour_store.progress()['status'],'completed')
        self.assertTrue(database.ledger().empty)
    def test_existing_account_no_invitation(self):
        with database.connection() as db:
            db.execute('DELETE FROM tour_progress WHERE account_id=?',(self.a,))
        set_business(self.a)
        self.assertIsNone(tour_store.progress())
        tour_store.update('in_progress','dashboard')
        self.assertEqual(tour_store.progress()['status'],'in_progress')
    def test_copy_and_navigation_registry(self):
        for language in ('English','Hindi','Kannada'):
            self.assertEqual(len(COPY[language]['steps']),len(tour_store.STEPS))
            self.assertTrue(all(title and text for title,text in COPY[language]['steps']))
        self.assertEqual(set(PAGES),set(tour_store.STEPS))

if __name__ == '__main__': unittest.main()

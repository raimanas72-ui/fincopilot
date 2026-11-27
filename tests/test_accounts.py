import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch
import database
from services import auth
from services.business_context import set_business

class AccountTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.patch = patch.object(database, 'DB_PATH', Path(self.tmp.name)/'test.db')
        self.patch.start()
        database.init_db()
        auth.migrate()
        self.a = auth.signup('Alice','alice@example.com','long secure password 123','Alice shop','Retail','English','Improve cash')
        self.b = auth.signup('Bob','bob@example.com','another secure password 123','Bob shop','Retail','Hindi','Collect dues')
    def tearDown(self):
        set_business(None)
        self.patch.stop()
        self.tmp.cleanup()
    def test_login_duplicate_and_empty(self):
        self.assertIsNone(auth.login('alice@example.com','wrong'))
        self.assertEqual(auth.login('alice@example.com','long secure password 123')['id'],self.a)
        with self.assertRaises(ValueError): auth.signup('X','ALICE@example.com','long secure password 123','X','Retail','English','X')
        set_business(self.a)
        self.assertTrue(database.ledger().empty)
    def test_validation_password_hash_and_atomic_failure(self):
        with self.assertRaises(ValueError):
            auth.signup('','bad','short','Shop','Retail','English')
        with self.assertRaises(ValueError):
            auth.signup('Owner','valid@example.com','longonlyletters','Shop','Retail','English')
        with database.connection() as db:
            row = db.execute('SELECT password_hash FROM accounts WHERE id=?',(self.a,)).fetchone()
            self.assertTrue(row['password_hash'].startswith('$argon2'))
            self.assertNotIn('long secure password 123', row['password_hash'])
            db.execute("CREATE TRIGGER reject_signup BEFORE INSERT ON accounts BEGIN SELECT RAISE(ABORT, 'forced failure'); END")
        with self.assertRaises(ValueError):
            auth.signup('New','new@example.com','strong password 123','New shop','Retail','English')
        with database.connection() as db:
            self.assertEqual(db.execute("SELECT COUNT(*) FROM accounts WHERE email='new@example.com'").fetchone()[0], 0)
            self.assertEqual(db.execute('SELECT COUNT(*) FROM accounts').fetchone()[0], 2)
            self.assertEqual(db.execute('SELECT COUNT(*) FROM audit_log').fetchone()[0], 0)
    def test_ledger_and_history_isolation(self):
        set_business(self.a)
        ident = database.insert_transaction({'date':'2026-10-05','type':'sale','party':'Example','item':'Item','quantity':1,'amount':100,'payment_mode':'cash','status':'paid'})
        database.audit('test')
        database.save_reconciliation({'example':1})
        set_business(self.b)
        self.assertTrue(database.ledger().empty)
        self.assertTrue(database.audits().empty)
        self.assertIsNone(database.latest_reconciliation())
        with self.assertRaises(ValueError): database.delete_transaction(ident)
        with self.assertRaises(ValueError):
            database.update_transaction(ident,{'date':'2026-10-05','type':'sale','party':'Example','item':'Item','quantity':1,'amount':50,'payment_mode':'cash','status':'paid'})
        set_business(self.a)
        self.assertEqual(len(database.ledger()),1)
        set_business(None)
        with self.assertRaises(PermissionError): database.ledger()
    def test_voice_and_gst_guessed_id_are_denied(self):
        from agents import voice_agent
        from services import gst_store
        set_business(self.a)
        with patch.object(voice_agent.llm, 'extract', return_value={'transaction_type':'sale','party':'Client','amount':100,'payment_mode':'cash','date':'2026-10-01','confidence':1}):
            proposal = voice_agent.propose('Fictional sale')
        gst_store.initialize()
        gst_store.save_profile(self.a,'29ABCDE9999F1Z5','A','29')
        payload = (Path(__file__).resolve().parents[1]/'data/gst/DEMO_ONLY_purchase_invoices.csv').read_bytes()
        gst_store.save_reviewed(payload,self.a,'demo.csv',True)
        invoice_id = gst_store.invoices(self.a)[0]['id']
        set_business(self.b)
        record = {'date':'2026-10-01','type':'sale','party':'Client','item':'Item','quantity':1,'amount':100,'payment_mode':'cash','status':'paid'}
        with self.assertRaises(ValueError): voice_agent.confirm(proposal['proposal_id'],record)
        with self.assertRaises(PermissionError): gst_store.invoices(self.a)
        with self.assertRaises(PermissionError): gst_store.lines(invoice_id,self.a)
        with self.assertRaises(PermissionError): gst_store.save_reviewed(payload,self.a,'demo.csv')
        self.assertEqual(gst_store.lines(invoice_id,self.b),[])
        self.assertTrue(database.ledger().empty)

    def test_revoked_session_cannot_read_or_change_ledger(self):
        from services import auth_sessions
        from services.business_context import bind_session
        token=auth_sessions.issue(self.a,'synthetic-connection')
        bind_session(token,self.a,'synthetic-connection')
        record={'date':'2026-10-05','type':'sale','party':'Example','item':'Item','quantity':1,'amount':100,'payment_mode':'cash','status':'paid'}
        ident=database.insert_transaction(record)
        auth_sessions.revoke(token,'synthetic-connection')
        for action in (lambda:database.ledger(),lambda:database.insert_transaction(record),lambda:database.update_transaction(ident,record),lambda:database.delete_transaction(ident)):
            with self.assertRaises(PermissionError):action()
        set_business(self.a)
        self.assertEqual(len(database.ledger()),1)
    def test_legacy_records_preserved_and_not_assigned(self):
        with database.connection() as db:
            db.execute("INSERT INTO transactions (business_id,date,type,party,item,quantity,amount,payment_mode,status,source) VALUES ('demo-business','2026-01-01','sale','Legacy','item',1,10,'cash','paid','legacy')")
            db.execute("INSERT INTO audit_log(actor,action,outcome) VALUES ('legacy','legacy','ok')")
        set_business(self.a)
        self.assertTrue(database.ledger().empty)
        self.assertTrue(database.audits().empty)
        with database.connection() as db:
            self.assertEqual(db.execute("SELECT COUNT(*) FROM transactions WHERE business_id='demo-business'").fetchone()[0],1)
            self.assertEqual(db.execute("SELECT COUNT(*) FROM audit_log WHERE business_id IS NULL").fetchone()[0],1)
        self.assertTrue(list(Path(self.tmp.name).glob('*before_accounts_*.db')))
    def test_throttle_does_not_lock_out_correct_password(self):
        for _ in range(5): self.assertIsNone(auth.login('alice@example.com','incorrect'))
        with database.connection() as db:
            before=db.execute('SELECT blocked_until FROM login_attempts WHERE email=?',('alice@example.com',)).fetchone()[0]
        self.assertIsNone(auth.login('alice@example.com','incorrect'))
        with database.connection() as db:
            after=db.execute('SELECT blocked_until FROM login_attempts WHERE email=?',('alice@example.com',)).fetchone()[0]
        self.assertEqual(before,after)
        self.assertEqual(auth.login('alice@example.com','long secure password 123')['id'],self.a)
        set_business(self.a)
        self.assertFalse(auth.verify_password(self.a,'incorrect'))
        self.assertTrue(auth.verify_password(self.a,'long secure password 123'))
        with self.assertRaises(PermissionError):auth.verify_password(self.b,'another secure password 123')
    def test_failed_attempt_window_expires_without_extension(self):
        with patch.object(auth.time,'time',return_value=100.0),patch.object(auth.time,'sleep') as delay:
            for _ in range(5):self.assertIsNone(auth.login('alice@example.com','incorrect'))
            self.assertIsNone(auth.login('alice@example.com','incorrect'))
            delay.assert_called_once_with(1)
            with database.connection() as db:
                row=db.execute('SELECT failures,blocked_until FROM login_attempts WHERE email=?',('alice@example.com',)).fetchone()
                self.assertEqual((row['failures'],row['blocked_until']),(5,160.0))
        with patch.object(auth.time,'time',return_value=161.0):
            self.assertIsNone(auth.login('alice@example.com','incorrect'))
            with database.connection() as db:
                row=db.execute('SELECT failures,blocked_until FROM login_attempts WHERE email=?',('alice@example.com',)).fetchone()
                self.assertEqual((row['failures'],row['blocked_until']),(1,0.0))
    def test_upgrade_preserves_preexisting_legacy_rows(self):
        with tempfile.TemporaryDirectory() as folder:
            with patch.object(database, 'DB_PATH', Path(folder)/'old.db'):
                database.init_db()
                with database.connection() as db:
                    db.execute("INSERT INTO audit_log(actor,action,outcome) VALUES ('legacy','legacy','ok')")
                    db.execute("INSERT INTO transactions (business_id,date,type,party,item,quantity,amount,payment_mode,status,source) VALUES ('demo-business','2026-01-01','sale','Legacy','item',1,10,'cash','paid','legacy')")
                auth.migrate()
                auth.migrate()
                new = auth.signup('Owner','new@example.com','secure password 123','Shop','Retail','English')
                set_business(new)
                self.assertTrue(database.ledger().empty)
                self.assertTrue(database.audits().empty)
                with database.connection() as db:
                    self.assertEqual(db.execute('SELECT COUNT(*) FROM transactions').fetchone()[0],1)
                    self.assertEqual(db.execute('SELECT COUNT(*) FROM audit_log WHERE business_id IS NULL').fetchone()[0],1)
                self.assertTrue(list(Path(folder).glob('*before_accounts_*.db')))
    def test_migration_repeat(self):
        auth.migrate()
        self.assertEqual(auth.login('alice@example.com','long secure password 123')['id'],self.a)

if __name__ == '__main__': unittest.main()

import io
import sqlite3
import tempfile
import unittest
import wave
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import patch

import database
from services import advisor_store, auth, audio_player, locale_runtime, speech_to_text
from services.business_context import set_business
from services.sqlite_backup import snapshot


class StoragePrivacyTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.root = Path(self.tmp.name)
        self.path_patch = patch.object(database, 'DB_PATH', self.root / 'source' / 'finance.db')
        self.path_patch.start()
        database.init_db(); auth.migrate()
        self.a = auth.signup('Alice', 'alice@example.test', 'strong password 123', 'A', 'Retail', 'English')
        self.b = auth.signup('Bob', 'bob@example.test', 'strong password 456', 'B', 'Retail', 'Hindi')

    def tearDown(self):
        set_business(None); self.path_patch.stop(); self.tmp.cleanup()

    def test_restore_preserves_ownership_records_audit_and_conversations(self):
        set_business(self.a)
        ident = database.insert_transaction({'date':'2026-10-05','type':'sale','party':'Synthetic','item':'Item','quantity':1,'amount':100,'payment_mode':'cash','status':'paid'})
        database.audit('synthetic_review', str(ident), {'transaction_id':ident})
        conv = advisor_store.create(); advisor_store.save(conv, {'messages':['synthetic']})
        set_business(self.b); database.audit('synthetic_other')
        backup = self.root / 'backup'; restored = self.root / 'restore'; backup.mkdir(); restored.mkdir()
        snapshot(database.DB_PATH, backup / 'finance.db')
        snapshot(database.DB_PATH.with_name('advisor_conversations.db'), backup / 'advisor_conversations.db')
        snapshot(backup / 'finance.db', restored / 'finance.db')
        snapshot(backup / 'advisor_conversations.db', restored / 'advisor_conversations.db')
        with self.assertRaises(FileExistsError): snapshot(database.DB_PATH, restored / 'finance.db')
        with patch.object(database, 'DB_PATH', restored / 'finance.db'):
            with database.connection() as db:
                self.assertEqual(db.execute('SELECT count(*) FROM accounts').fetchone()[0], 2)
                self.assertEqual(db.execute('SELECT count(*) FROM transactions').fetchone()[0], 1)
                self.assertEqual(db.execute('SELECT count(*) FROM audit_log').fetchone()[0], 2)
            set_business(self.a)
            self.assertEqual(len(database.ledger()), 1); self.assertEqual(len(database.audits()), 1)
            self.assertEqual(advisor_store.load(conv)['messages'], ['synthetic'])
            set_business(self.b)
            self.assertTrue(database.ledger().empty); self.assertEqual(len(database.audits()), 1)
            with self.assertRaises(PermissionError): advisor_store.load(conv)

    def test_snapshot_failure_removes_destination(self):
        target = self.root / 'broken.db'
        real_connect = sqlite3.connect
        def connect(*args, **kwargs):
            if str(args[0]) == str(target): raise sqlite3.OperationalError('synthetic failure')
            return real_connect(*args, **kwargs)
        with patch('services.sqlite_backup.sqlite3.connect', side_effect=connect):
            with self.assertRaises(sqlite3.OperationalError): snapshot(database.DB_PATH, target)
        self.assertFalse(target.exists())

    def test_audio_cache_never_reuses_other_account(self):
        class Slot:
            def button(self, *args, **kwargs): return False
        state = {}
        fake = SimpleNamespace(session_state=state, empty=lambda:Slot())
        with patch.object(audio_player, 'st', fake), patch.object(audio_player, 'voice_identity', return_value='voice'):
            set_business(self.a)
            import hashlib
            digest = hashlib.sha256(f'{self.a}\0en\0voice\0normalization-v2\0same'.encode()).hexdigest()
            state['_speech_player_test'] = {'digest':digest, 'audio':b'private audio'}
            set_business(self.b)
            audio_player.speech_player('same', 'test', 'en')
            self.assertNotIn('_speech_player_test', state)

    def test_transcription_closes_owned_buffer_on_success_and_error(self):
        data = io.BytesIO()
        with wave.open(data, 'wb') as out:
            out.setnchannels(1); out.setsampwidth(2); out.setframerate(8000); out.writeframes(b'\0\0' * 80)
        for fail in (False, True):
            streams=[]
            class Model:
                def transcribe(self, stream, **kwargs):
                    streams.append(stream)
                    def segments():
                        if fail: raise RuntimeError('private transcript')
                        yield SimpleNamespace(text=' sample ')
                    return segments(), None
            with patch.object(speech_to_text, 'get_model', return_value=Model()), patch('tempfile.mkstemp', side_effect=AssertionError('disk temporary file')):
                if fail:
                    with self.assertRaises(RuntimeError): speech_to_text.transcribe(data.getvalue())
                else: self.assertEqual(speech_to_text.transcribe(data.getvalue()), 'sample')
            self.assertTrue(streams[0].closed)

    def test_csv_closes_parser_buffer_on_success_and_failure(self):
        from utils import upload_safety
        original = io.StringIO
        for content, fails in ((b'name\nsample\n', False), (b'name\n"bad', True)):
            streams = []
            def make_stream(*args, **kwargs):
                stream = original(*args, **kwargs); streams.append(stream); return stream
            with patch.object(upload_safety.io, 'StringIO', side_effect=make_stream), patch('tempfile.mkstemp', side_effect=AssertionError('disk temporary file')):
                if fails:
                    with self.assertRaises(ValueError): upload_safety.csv_rows(content, ['name'])
                else: self.assertEqual(len(upload_safety.csv_rows(content, ['name'])[1]), 1)
            self.assertTrue(streams[0].closed)

    def test_unknown_errors_and_speech_diagnostics_do_not_echo_content(self):
        with patch.object(locale_runtime, 'language', return_value='en'):
            self.assertNotIn('private customer', locale_runtime.error_text(ValueError('private customer')))
        self.assertNotIn('private customer', audio_player.speech_diagnostic(FileNotFoundError('private customer'), 'en'))

    def test_failed_upload_audit_omits_filename_and_input(self):
        from ingestion import import_csv
        set_business(self.a)
        upload = io.BytesIO(b'private customer data')
        upload.name = 'private customer filename.csv'
        with self.assertRaises(ValueError): import_csv(upload)
        with database.connection() as db:
            row = db.execute("SELECT input_summary,details,outcome FROM audit_log WHERE action='csv_upload'").fetchone()
        self.assertNotIn('private customer', str(tuple(row)))
        self.assertEqual(row['outcome'], 'failed')

    def test_proposal_audit_keeps_reference_without_transcript(self):
        from agents import voice_agent
        set_business(self.a)
        with patch.object(voice_agent.llm, 'extract', return_value={'transaction_type':'sale','party':'Private party','amount':100,'payment_mode':'cash','date':'2026-10-01','confidence':1}):
            proposal = voice_agent.propose('private transcript')
        with database.connection() as db:
            row = db.execute("SELECT input_summary,details FROM audit_log WHERE action='voice_transaction_proposal'").fetchone()
            original = db.execute('SELECT transcript FROM voice_proposals WHERE id=?', (proposal['proposal_id'],)).fetchone()
        self.assertNotIn('private transcript', str(tuple(row)))
        self.assertNotIn('Private party', str(tuple(row)))
        self.assertIn(str(proposal['proposal_id']), str(tuple(row)))
        self.assertEqual(original[0], 'private transcript')

if __name__ == '__main__': unittest.main()

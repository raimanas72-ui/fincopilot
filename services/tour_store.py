"""Versioned, account-scoped tour progress."""
import sqlite3
from datetime import datetime
import database
from services.business_context import business_id

VERSION = 1
STEPS = ('dashboard','period','transactions','import','receivables','questions','voice','history','settings')
STATUSES = ('not_started','in_progress','completed','skipped')


def migrate():
    with database.connection() as db:
        if db.execute("SELECT 1 FROM sqlite_master WHERE type='table' AND name='tour_progress'").fetchone():
            return
        backup = database.DB_PATH.with_name(database.DB_PATH.stem + '_before_tour_' + datetime.now().strftime('%Y%m%d_%H%M%S_%f') + '.db')
        target = sqlite3.connect(backup)
        try:
            db.backup(target)
        finally:
            target.close()
        db.execute('BEGIN IMMEDIATE')
        db.execute('''CREATE TABLE IF NOT EXISTS tour_progress (
            account_id TEXT PRIMARY KEY REFERENCES accounts(id),
            status TEXT NOT NULL CHECK(status IN ('not_started','in_progress','completed','skipped')),
            step_id TEXT NOT NULL, version INTEGER NOT NULL)''')
        db.execute('INSERT OR IGNORE INTO auth_schema_versions(version) VALUES (2)')


def add_new_account(db, account_id):
    db.execute('INSERT INTO tour_progress VALUES (?,?,?,?)', (account_id, 'not_started', STEPS[0], VERSION))


def progress():
    with database.connection() as db:
        row = db.execute('SELECT status,step_id,version FROM tour_progress WHERE account_id=?', (business_id(),)).fetchone()
    if not row:
        return None  # Accounts predating the tour are not invited automatically.
    result = dict(row)
    if result['status'] not in STATUSES or result['step_id'] not in STEPS:
        return {'status': 'invalid', 'step_id': None, 'version': result['version']}
    return result


def update(status, step_id):
    if status not in STATUSES or step_id not in STEPS:
        raise ValueError('Invalid tour state')
    with database.connection() as db:
        db.execute('''INSERT INTO tour_progress(account_id,status,step_id,version) VALUES (?,?,?,?)
            ON CONFLICT(account_id) DO UPDATE SET status=excluded.status,step_id=excluded.step_id,version=excluded.version''',
            (business_id(), status, step_id, VERSION))

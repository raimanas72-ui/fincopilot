"""Local per-account advisor conversations, separate from the business ledger."""
import json
import sqlite3
import uuid
from contextlib import closing
from pathlib import Path
import database
from services.business_context import business_id


def _connect():
    path = Path(database.DB_PATH).resolve().with_name('advisor_conversations.db')
    db = sqlite3.connect(path)
    db.execute('CREATE TABLE IF NOT EXISTS conversations (id TEXT PRIMARY KEY, business_id TEXT NOT NULL, state TEXT NOT NULL, updated_at TEXT DEFAULT CURRENT_TIMESTAMP)')
    return db


def create():
    account = business_id(); ident = uuid.uuid4().hex
    with closing(_connect()) as db, db:
        db.execute('INSERT INTO conversations(id,business_id,state) VALUES(?,?,?)', (ident, account, json.dumps({'messages': [], 'scenario': None, 'inputs': {}})))
    return ident


def load(ident):
    with closing(_connect()) as db:
        row = db.execute('SELECT state FROM conversations WHERE id=? AND business_id=?', (str(ident), business_id())).fetchone()
    if row is None: raise PermissionError('Conversation not found')
    return json.loads(row[0])


def save(ident, state):
    payload = json.dumps(state, ensure_ascii=False)
    if len(payload) > 200_000: raise ValueError('Conversation is too long; start a new one')
    with closing(_connect()) as db, db:
        cur = db.execute('UPDATE conversations SET state=?, updated_at=CURRENT_TIMESTAMP WHERE id=? AND business_id=?', (payload, str(ident), business_id()))
        if cur.rowcount != 1: raise PermissionError('Conversation not found')


def recent():
    with closing(_connect()) as db:
        rows = db.execute('SELECT id,updated_at FROM conversations WHERE business_id=? ORDER BY updated_at DESC LIMIT 20', (business_id(),)).fetchall()
    return [{'id': r[0], 'updated_at': r[1]} for r in rows]

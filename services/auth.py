"""Local account storage. Existing records are never assigned to new accounts."""
import re
import secrets
import sqlite3
import time
import threading
import uuid
from datetime import datetime
from argon2 import PasswordHasher
from argon2.exceptions import VerifyMismatchError, VerificationError, InvalidHashError
import database

_hasher = PasswordHasher()
_DUMMY = _hasher.hash(secrets.token_urlsafe(32))
_verify_slots = threading.BoundedSemaphore(2)


def migrate():
    with database.connection() as db:
        done = db.execute("SELECT 1 FROM sqlite_master WHERE type='table' AND name='auth_schema_versions'").fetchone()
        if done and db.execute('SELECT 1 FROM auth_schema_versions WHERE version=1').fetchone():
            return
        backup = database.DB_PATH.with_name(database.DB_PATH.stem + '_before_accounts_' + datetime.now().strftime('%Y%m%d_%H%M%S_%f') + '.db')
        target = sqlite3.connect(backup)
        try:
            db.backup(target)
        finally:
            target.close()
        db.execute('BEGIN IMMEDIATE')
        db.execute('CREATE TABLE IF NOT EXISTS auth_schema_versions (version INTEGER PRIMARY KEY, applied_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP)')
        db.execute('''CREATE TABLE IF NOT EXISTS accounts (id TEXT PRIMARY KEY, email TEXT NOT NULL UNIQUE COLLATE NOCASE,
            password_hash TEXT NOT NULL, owner_name TEXT NOT NULL, shop_name TEXT NOT NULL, category TEXT NOT NULL,
            language TEXT NOT NULL CHECK(language IN ('English','Hindi','Kannada')), goals TEXT NOT NULL,
            is_demo INTEGER NOT NULL DEFAULT 0 CHECK(is_demo IN (0,1)))''')
        db.execute('CREATE TABLE IF NOT EXISTS login_attempts (email TEXT PRIMARY KEY, failures INTEGER NOT NULL, blocked_until REAL NOT NULL)')
        for table in ('audit_log','voice_proposals','reconciliation_runs'):
            columns = {r['name'] for r in db.execute('PRAGMA table_info(' + table + ')')}
            if columns and 'business_id' not in columns:
                db.execute('ALTER TABLE ' + table + ' ADD COLUMN business_id TEXT REFERENCES accounts(id)')
        db.execute('INSERT OR IGNORE INTO auth_schema_versions(version) VALUES(1)')


def validate_identity(owner, email):
    owner = str(owner).strip()
    email = str(email).strip().casefold()
    if not owner:
        raise ValueError('Owner name is required.')
    if len(email) > 254 or not re.fullmatch(r'[^\s@]+@[^\s@]+\.[^\s@]+', email):
        raise ValueError('Enter a valid email address.')
    return owner, email

def validate_credentials(owner, email, password):
    owner,email=validate_identity(owner,email)
    if len(password) < 12 or len(password) > 1024 or not any(c.isalpha() for c in password) or not any(c.isdigit() for c in password):
        raise ValueError('Password must contain 12 to 1024 characters, including a letter and a number.')
    return owner, email

def signup(owner, email, password, shop, category, language, goals=''):
    owner, email = validate_credentials(owner, email, password)
    return signup_prehashed(owner,email,_hasher.hash(password),shop,category,language,goals)

def signup_prehashed(owner, email, password_hash, shop, category, language, goals=''):
    """Persist a validated signup hash without retaining the plaintext between screens."""
    owner, email, shop, category, goals = (str(x).strip() for x in (owner,email,shop,category,goals))
    email=email.casefold()
    if not all((owner,shop,category)):
        raise ValueError('Complete all profile fields.')
    if len(email)>254 or not re.fullmatch(r'[^\s@]+@[^\s@]+\.[^\s@]+', email):
        raise ValueError('Enter a valid email address.')
    if language not in ('English','Hindi','Kannada'):
        raise ValueError('Choose a supported language preference.')
    from argon2 import extract_parameters, Type
    try:
        parameters=extract_parameters(password_hash)
        if parameters.type != Type.ID or parameters.memory_cost < _hasher.memory_cost or parameters.time_cost < _hasher.time_cost:raise ValueError('Invalid password hash')
    except (InvalidHashError,TypeError,ValueError):raise ValueError('Invalid password hash') from None
    from services import tour_store, localization
    tour_store.migrate()
    localization.migrate()
    business_id = uuid.uuid4().hex
    try:
        with database.connection() as db:
            db.execute('INSERT INTO accounts (id,email,password_hash,owner_name,shop_name,category,language,goals,is_demo,language_code) VALUES (?,?,?,?,?,?,?,?,?,?)', (business_id,email,password_hash,owner,shop,category,language,goals,0,localization.code(language)))
            tour_store.add_new_account(db, business_id)
    except sqlite3.IntegrityError as exc:
        raise ValueError('An account with this email already exists.') from exc
    return business_id


def hash_signup_password(password):
    return _hasher.hash(password)

def account_by_id(account_id):
    with database.connection() as db:
        row=db.execute('SELECT id,email,owner_name,shop_name,category,language,language_code,goals,is_demo FROM accounts WHERE id=?',(account_id,)).fetchone()
    return dict(row) if row else None

def verify_password(account_id, password):
    """Reauthentication primitive for future sensitive account changes."""
    from services.business_context import require_owner
    require_owner(account_id)
    with database.connection() as db:
        row=db.execute('SELECT password_hash FROM accounts WHERE id=?',(account_id,)).fetchone()
    slots=_verify_slots
    if not slots.acquire(timeout=1):return False
    try:
        try:return bool(_hasher.verify(row['password_hash'] if row else _DUMMY,str(password)[:1024])) and row is not None and len(str(password))<=1024
        except (VerifyMismatchError,VerificationError,InvalidHashError):return False
    finally:slots.release()

def login(email, password):
    email = str(email).strip().casefold()[:254]
    now = time.time()
    with database.connection() as db:
        row = db.execute('SELECT * FROM accounts WHERE email=?',(email,)).fetchone()
        previous = db.execute('SELECT blocked_until FROM login_attempts WHERE email=?',(email,)).fetchone()
    slots=_verify_slots
    if not slots.acquire(timeout=1):return None
    try:
        try:
            valid = _hasher.verify(row['password_hash'] if row else _DUMMY, str(password)[:1024]) and len(str(password))<=1024
        except (VerifyMismatchError, VerificationError, InvalidHashError):
            valid = False
        if not valid and previous and previous['blocked_until']>time.time():
            # Hold a bounded verification slot while delaying guesses; valid passwords
            # do not incur the per-email delay or extend the temporary window.
            time.sleep(1)
    finally:slots.release()
    now=time.time()
    with database.connection() as db:
        db.execute('BEGIN IMMEDIATE')
        attempt = db.execute('SELECT failures,blocked_until FROM login_attempts WHERE email=?',(email,)).fetchone()
        if row and valid:
            # A correct password is always accepted; wrong attempts cannot lock out the owner.
            current=db.execute('SELECT * FROM accounts WHERE id=? AND password_hash=?',(row['id'],row['password_hash'])).fetchone()
            if current is None:return None
            db.execute('DELETE FROM login_attempts WHERE email=?',(email,))
            return {k: current[k] for k in ('id','email','owner_name','shop_name','category','language','language_code','goals','is_demo')}
        if attempt and attempt['blocked_until'] > now:return None
        if not row or not valid:
            failures = (attempt['failures'] if attempt and not attempt['blocked_until'] else 0) + 1
            blocked = now + 60 if failures >= 5 else 0
            db.execute('INSERT INTO login_attempts VALUES (?,?,?) ON CONFLICT(email) DO UPDATE SET failures=excluded.failures,blocked_until=excluded.blocked_until',(email, failures, blocked))
            return None

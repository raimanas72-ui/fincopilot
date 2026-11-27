from services.business_context import business_id as current_business_id, require_owner
"""Reviewed, local-only GST import storage."""
import hashlib
import json
import sqlite3
from datetime import datetime

import database
from services.gst_import import preview_csv
from utils.gst_schema import ensure_gst_schema
from utils.gst_validation import required_text, validate_gstin


def initialize():
    # Back up the existing database before adding any schema, using SQLite's API.
    with database.connection() as db:
        exists = db.execute("SELECT 1 FROM sqlite_master WHERE type='index' AND name='gst_invoice_unique'").fetchone()
        if exists:
            return
        backup = database.DB_PATH.with_name(database.DB_PATH.stem + '_before_gst_import_' + datetime.now().strftime('%Y%m%d_%H%M%S_%f') + '.db')
        target = sqlite3.connect(backup)
        try:
            db.backup(target)
        finally:
            target.close()
    ensure_gst_schema()
    with database.connection() as db:
        db.execute('''CREATE TABLE IF NOT EXISTS gst_import_batches (
            id INTEGER PRIMARY KEY, business_id TEXT NOT NULL REFERENCES gst_business_profiles(business_id),
            source_name TEXT NOT NULL, sha256 TEXT NOT NULL, demo INTEGER NOT NULL CHECK(demo IN (0,1)),
            reviewed_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
            UNIQUE(business_id, sha256))''')
        db.execute('''CREATE TABLE IF NOT EXISTS gst_import_sources (
            document_id INTEGER PRIMARY KEY REFERENCES gst_documents(id),
            batch_id INTEGER NOT NULL REFERENCES gst_import_batches(id), source_rows TEXT NOT NULL)''')
        db.execute('''CREATE UNIQUE INDEX IF NOT EXISTS gst_invoice_unique ON gst_documents
            (business_id, direction, supplier_gstin, document_type, document_number COLLATE NOCASE, document_date)''')


def save_profile(business_id, gstin, legal_name, state_code):
    require_owner(business_id)
    business_id = required_text(business_id, 'Business ID')
    gstin = validate_gstin(gstin)
    legal_name = required_text(legal_name, 'Legal name')
    if state_code != gstin[:2]:
        raise ValueError('State code must match the first two characters of the GSTIN')
    with database.connection() as db:
        require_owner(business_id)
        old = db.execute('SELECT gstin FROM gst_business_profiles WHERE business_id=?', (business_id,)).fetchone()
        if old and old['gstin'] != gstin and db.execute('SELECT 1 FROM gst_documents WHERE business_id=?', (business_id,)).fetchone():
            raise ValueError('GSTIN cannot be changed after invoices have been saved; create another profile')
        db.execute('''INSERT INTO gst_business_profiles (business_id,gstin,legal_name,state_code,registration_type,filing_frequency)
            VALUES (?,?,?,?, 'regular','monthly') ON CONFLICT(business_id) DO UPDATE SET
            gstin=excluded.gstin, legal_name=excluded.legal_name, state_code=excluded.state_code, updated_at=CURRENT_TIMESTAMP''',
            (business_id, gstin, legal_name, state_code))


def profiles():
    with database.connection() as db:
        return [dict(row) for row in db.execute('SELECT * FROM gst_business_profiles WHERE business_id=? ORDER BY legal_name', (current_business_id(),))]


def validate_for_business(data, business_id):
    require_owner(business_id)
    result = preview_csv(data)
    with database.connection() as db:
        profile = db.execute('SELECT gstin FROM gst_business_profiles WHERE business_id=?', (business_id,)).fetchone()
        if not profile:
            raise ValueError('Select an existing GST profile')
        for group in result['documents']:
            h = group['header']
            owner = h['recipient_gstin'] if h['direction'] == 'purchase' else h['supplier_gstin']
            if owner != profile['gstin']:
                result['errors'].append({'row': group['source_rows'][0], 'message': 'Invoice GSTIN does not match the selected business and direction'})
            duplicate = db.execute('''SELECT 1 FROM gst_documents WHERE business_id=? AND direction=? AND supplier_gstin=?
                AND document_type=? AND document_number=? COLLATE NOCASE AND document_date=?''',
                (business_id,h['direction'],h['supplier_gstin'],h['document_type'],h['document_number'],h['document_date'])).fetchone()
            if duplicate:
                result['errors'].append({'row': group['source_rows'][0], 'message': 'Invoice already exists for this business'})
    result['structurally_valid'] = not result['errors']
    return result


def save_reviewed(data, business_id, source_name, demo=False):
    require_owner(business_id)
    result = validate_for_business(data, business_id)
    if not result['structurally_valid']:
        raise ValueError('Batch has validation errors; nothing was saved')
    digest = hashlib.sha256(data).hexdigest()
    source_name = required_text(source_name, 'Source filename')
    try:
        with database.connection() as db:
            db.execute('BEGIN IMMEDIATE')
            require_owner(business_id)
            # Recheck ownership under the same write lock used for insertion.
            owner = db.execute('SELECT gstin FROM gst_business_profiles WHERE business_id=?', (business_id,)).fetchone()
            if not owner:
                raise ValueError('Business profile no longer exists')
            batch = db.execute('INSERT INTO gst_import_batches (business_id,source_name,sha256,demo) VALUES (?,?,?,?)', (business_id,source_name,digest,int(demo))).lastrowid
            for group in result['documents']:
                h = group['header']
                if (h['recipient_gstin'] if h['direction']=='purchase' else h['supplier_gstin']) != owner['gstin']:
                    raise ValueError('Business GSTIN changed; review the batch again')
                cols = ['direction','document_type','supplier_gstin','recipient_gstin','party_name','document_number','document_date','place_of_supply','reverse_charge','invoice_total_paise']
                doc = db.execute('''INSERT INTO gst_documents (business_id,direction,document_type,supplier_gstin,recipient_gstin,party_name,document_number,document_date,place_of_supply,reverse_charge,invoice_total_paise,source_name,source_row,review_status) VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?,'reviewed')''', (business_id, *(h[c] for c in cols), source_name, group['source_rows'][0])).lastrowid
                db.execute('INSERT INTO gst_import_sources VALUES (?,?,?)', (doc,batch,json.dumps(group['source_rows'])))
                for line in group['lines']:
                    cols = ['line_number','description','hsn_sac','taxable_value_paise','gst_rate_basis_points','cgst_paise','sgst_utgst_paise','igst_paise','cess_paise']
                    db.execute('''INSERT INTO gst_document_lines (document_id,line_number,description,hsn_sac,taxable_value_paise,gst_rate_basis_points,cgst_paise,sgst_utgst_paise,igst_paise,cess_paise) VALUES (?,?,?,?,?,?,?,?,?,?)''', (doc, *(line[c] for c in cols)))
            # An idle session may expire while a large batch is being processed.
            # Recheck before the context manager commits the entire transaction.
            require_owner(business_id)
        return len(result['documents'])
    except sqlite3.IntegrityError as exc:
        raise ValueError('Duplicate file or invoice, or invalid database reference; no invoices were saved') from exc


def invoices(business_id):
    require_owner(business_id)
    with database.connection() as db:
        return [dict(row) for row in db.execute('''SELECT d.*, b.demo, b.sha256, s.source_rows FROM gst_documents d
            LEFT JOIN gst_import_sources s ON s.document_id=d.id LEFT JOIN gst_import_batches b ON b.id=s.batch_id
            WHERE d.business_id=? ORDER BY d.document_date DESC,d.id DESC''', (business_id,))]


def lines(document_id, business_id):
    require_owner(business_id)
    with database.connection() as db:
        return [dict(row) for row in db.execute('''SELECT l.* FROM gst_document_lines l JOIN gst_documents d ON d.id=l.document_id
            WHERE l.document_id=? AND d.business_id=? ORDER BY l.line_number''', (document_id,business_id))]

from services.business_context import business_id
"""Atomic CSV validation and import."""
import hashlib
import json
from database import audit, connection
from utils.validation import REQUIRED, validate_transaction
from utils.upload_safety import csv_rows


def import_csv(upload):
    """Validate the entire CSV before inserting any row."""
    try:
        data,rows=csv_rows(upload,REQUIRED)
        records = []
        for row_number, row in rows:
            try:
                records.append(validate_transaction(row))
            except ValueError as exc:
                raise ValueError(f"CSV row {row_number}: {exc}") from exc
        # Fingerprint validated records so harmless encoding/newline differences
        # do not create a second copy of the same ordered transaction batch.
        digest=hashlib.sha256(json.dumps(records,sort_keys=True,separators=(',',':'),ensure_ascii=False).encode('utf-8')).hexdigest()
        account=business_id()
        with connection() as db:
            db.execute('BEGIN IMMEDIATE')
            if db.execute("SELECT 1 FROM audit_log WHERE business_id=? AND action='csv_import_fingerprint' AND input_summary=?",(account,digest)).fetchone():
                raise ValueError('This file was already imported for this shop.')
            db.executemany("""INSERT INTO transactions
              (business_id,date,type,party,item,quantity,amount,payment_mode,status,source)
              VALUES(?,?,?,?,?,?,?,?,?,?)""", [
                (account, *(r[k] for k in ["date","type","party","item","quantity","amount","payment_mode","status"]), "csv") for r in records
              ])
            if business_id()!=account:raise PermissionError('Authentication required')
            db.execute("INSERT INTO audit_log(business_id,actor,action,input_summary,details,confirmation_status,outcome) VALUES(?,?,?,?,?,?,?)",
                       (account,'local-user','csv_import_fingerprint',digest,json.dumps({'rows':len(records)}),'n/a','ok'))
        return len(records)
    except Exception as exc:
        import re
        match=re.match(r'CSV row (\d+):',str(exc))
        audit("csv_upload", "Import rejected", {"category": "validation" if isinstance(exc,ValueError) else "operation", "source_row": int(match.group(1)) if match else None}, outcome="failed")
        raise

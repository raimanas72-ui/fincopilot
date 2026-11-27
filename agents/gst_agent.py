"""GST reconciliation agent: local uploads -> traceable review-only exceptions."""
import hashlib
import json
from database import connection
from services.business_context import business_id
from utils.upload_safety import read_bounded, MAX_CSV_BYTES
from utils.matching import reconcile


def run(purchases, gstr2b, fuzzy=True, amount_tolerance=1.0):
    """Save the summary and source-row exceptions for later briefing alerts."""
    left=read_bounded(purchases,MAX_CSV_BYTES);right=read_bounded(gstr2b,MAX_CSV_BYTES)
    summary, details = reconcile(left, right, fuzzy, amount_tolerance)
    exceptions = details[details.classification != "matched"].to_dict("records")
    digest=hashlib.sha256(len(left).to_bytes(8,'big')+left+len(right).to_bytes(8,'big')+right+json.dumps([bool(fuzzy),float(amount_tolerance)]).encode()).hexdigest()
    account=business_id()
    with connection() as db:
        db.execute('BEGIN IMMEDIATE')
        if db.execute("SELECT 1 FROM audit_log WHERE business_id=? AND action='reconciliation_fingerprint' AND input_summary=?",(account,digest)).fetchone():
            raise ValueError('This comparison was already saved for this shop.')
        db.execute('INSERT INTO reconciliation_runs(business_id,summary,details_json) VALUES(?,?,?)',(account,json.dumps(summary),json.dumps(exceptions,default=str)))
        if business_id()!=account:raise PermissionError('Authentication required')
        db.execute("INSERT INTO audit_log(business_id,actor,action,input_summary,details,confirmation_status,outcome) VALUES(?,?,?,?,?,?,?)",
                   (account,'local-user','reconciliation_fingerprint',digest,json.dumps({'summary':summary}),'n/a','ok'))
    return summary, details

"""Bookkeeping agent: validated transaction input -> saved row ID."""
from database import audit, insert_transaction


def save(fields, source="manual"):
    tx_id=insert_transaction(fields,source)
    audit("manual_transaction" if source=="manual" else "voice_transaction_saved", str(fields.get("party")), {"id":tx_id,"fields":fields}, "confirmed" if source=="voice" else "n/a")
    return {"transaction_id":tx_id}

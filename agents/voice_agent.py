from services.business_context import business_id
"""Voice agent: audio transcription, field proposal, confirmation, and speech."""
import json
from database import audit, connection
from services import llm, speech_to_text, text_to_speech


def transcript(audio):
    return speech_to_text.transcribe(audio)


def propose(text):
    """Persist only a proposal, never a transaction."""
    raw=llm.extract(text)
    fields={"type":raw.get("transaction_type"),"party":raw.get("party"),
            "amount":raw.get("amount"),"payment_mode":raw.get("payment_mode"),"date":raw.get("date")}
    try: confidence=float(raw.get("confidence") or 0)
    except (ValueError,TypeError): confidence=0
    confidence=max(0,min(1,confidence))
    with connection() as db:
        cur=db.execute("INSERT INTO voice_proposals(business_id,transcript,parsed_fields,confidence) VALUES(?,?,?,?)",
                       (business_id(),text,json.dumps(fields),confidence))
        proposal_id=cur.lastrowid
    audit("voice_transaction_proposal",str(proposal_id),{"proposal_id":proposal_id,"confidence":confidence},"pending")
    return {"proposal_id":proposal_id,"fields":fields,"confidence":confidence}


def confirm(proposal_id, clean_fields):
    """Commit once only after an explicit UI confirmation and validation."""
    from utils.validation import validate_transaction
    record=validate_transaction(clean_fields)
    with connection() as db:
        row=db.execute("SELECT confirmation_status FROM voice_proposals WHERE id=? AND business_id=?",(proposal_id,business_id())).fetchone()
        if not row or row[0]!="pending":
            raise ValueError("Proposal is no longer pending")
        cur=db.execute("""INSERT INTO transactions (business_id,date,type,party,item,quantity,amount,payment_mode,status,source)
          VALUES(?,?,?,?,?,?,?,?,?,?)""",(business_id(),*(record[k] for k in ["date","type","party","item","quantity","amount","payment_mode","status"]),"voice"))
        tx_id=cur.lastrowid
        db.execute("UPDATE voice_proposals SET parsed_fields=?, confirmation_status='confirmed',saved_transaction_id=? WHERE id=? AND business_id=?",
                   (json.dumps(record),tx_id,proposal_id,business_id()))
    # Keep the confirmed financial snapshot: the ledger can subsequently be edited.
    audit("voice_transaction_confirmation",str(proposal_id),{"transaction_id":tx_id,"fields":record},"confirmed")
    return tx_id


def say(text):
    return text_to_speech.speak(text)

"""OpenAI used only for intent, extraction, and wording; never data access."""
import json
import os
import re
from datetime import date
from openai import OpenAI

INTENTS = {"monthly_sales", "monthly_expenses", "outstanding_dues", "cash_flow_summary",
           "gstr2b_reconciliation_status", "daily_briefing", "receivables_top",
           "receivables_reminder", "unknown"}


def client():
    if not os.getenv("OPENAI_API_KEY"):
        raise RuntimeError("Set OPENAI_API_KEY in .env to use AI and speech features")
    return OpenAI(api_key=os.environ["OPENAI_API_KEY"], timeout=25)


def ask_json(system, user):
    import urllib.request

    payload = {
        "model": "fincopilot-local",
        "messages": [
            {"role": "system", "content": system + " Return one valid JSON object."},
            {"role": "user", "content": user}
        ],
        "format": "json",
        "stream": False,
        "think": False,
        "options": {
            "temperature": 0,
            "num_ctx": 4096,
            "num_predict": 512
        }
    }

    request = urllib.request.Request(
        "http://localhost:11434/api/chat",
        data=json.dumps(payload).encode("utf-8"),
        headers={"Content-Type": "application/json"},
        method="POST"
    )

    with urllib.request.urlopen(request, timeout=180) as response:
        result = json.loads(response.read().decode("utf-8"))

    content = result["message"]["content"].strip()
    parsed = json.loads(content)
    if not isinstance(parsed, dict):
        raise ValueError("The local model must return a JSON object.")
    return parsed


def _receivables_intent(text):
    """Resolve explicit aggregate and ranking questions before model routing."""
    text = str(text).casefold()
    customer = re.search(r'\bcustomers?\b|\bclients?\b|ग्राहक|कस्टमर|ಗ್ರಾಹಕ|ಗಿರಾಕಿ', text)
    debt = re.search(r'\bow(?:e|es|ed|ing)\b|\bdue\b|\bdues\b|\boutstanding\b|\bbalance\b|बकाय|बाकी|देना|देने|उधार|ಬಾಕಿ|ಕೊಡಬೇಕ|ನೀಡಬೇಕ|ಸಾಲ', text)
    if not customer or not debt:
        return None
    ranking = re.search(r'\b(?:which|who|top|largest|highest|most)\b|कौन|किस|सबसे|अधिकतम|ಯಾವ|ಯಾರು|ಅತಿ\s*ಹೆಚ್ಚು|ಹೆಚ್ಚಿನ', text)
    if ranking:
        return 'receivables_top'
    aggregate = re.search(r'\b(?:how much|total|overall|all customers|customers owe me)\b|कितना|कितनी|कितने|कुल|ಎಷ್ಟು|ಒಟ್ಟು', text)
    if aggregate:
        return 'outstanding_dues'
    return None


def classify(text):
    """Pick exactly one allowed intent; default to unknown on failure."""
    direct = _receivables_intent(text)
    if direct:
        return direct
    try:
        obj=ask_json("The question may be in English, Hindi, Kannada, or mixed language. Classify it into exactly one intent: " + ", ".join(sorted(INTENTS)) +
                     ". Use daily_briefing for 'what should I focus on today', receivables_top for 'which customers owe me the most', "
                     "outstanding_dues for the total customers owe, including 'how much do customers owe me'; use receivables_top only for ranking or identifying customers, "
                     "receivables_reminder for drafting a customer payment reminder, and monthly_expenses for top expenses. "
                     "Only return {\"intent\":\"...\"}.", text)
        return obj.get("intent") if obj.get("intent") in INTENTS else "unknown"
    except Exception:
        return "unknown"


def extract(text):
    import re

    result = ask_json(
        f"Today is {date.today().isoformat()}. Extract one transaction from English, Hindi, Kannada or mixed language. Preserve the original party name. "
        "Return keys: transaction_type, party, amount, payment_mode, date, confidence. "
        "Allowed transaction_type: sale,purchase,expense,customer_payment,supplier_payment. "
        "Allowed payment_mode: cash,upi,bank,credit. Date format: YYYY-MM-DD. "
        "Use null for missing or uncertain fields. "
        "Never assume cash. A sale does not imply any payment mode. "
        "Never invent an amount or party. Confidence must be between 0 and 1.",
        text
    )

    patterns = {
        "cash": r"\bcash\b|नकद|नक़द|नगद|ನಗದು",
        "upi": r"\bupi\b|यूपीआई|ಯುಪಿಐ",
        "bank": r"\b(?:bank|neft|rtgs|imps)\b|बैंक|ಬ್ಯಾಂಕ್",
        "credit": r"\b(?:credit|unpaid)\b|उधार|अवैतनिक|ಸಾಲ|ಪಾವತಿಯಾಗಿಲ್ಲ"
    }
    mentioned = {
        mode for mode, pattern in patterns.items()
        if re.search(pattern, text, flags=re.IGNORECASE)
    }

    if len(mentioned) != 1 or result.get("payment_mode") not in mentioned or re.search(r"\b(?:not|no|without)\b|नहीं|नही|ಇಲ್ಲ|ಅಲ್ಲ", text, re.I):
        result["payment_mode"] = None
        result["confidence"] = 0

    return result


def phrase(canonical):
    """Polish a database-backed sentence without permitting new numbers."""
    try:
        obj=ask_json("Rewrite the provided sentence briefly and plainly. Preserve every digit, currency amount and meaning exactly; add no facts. Output {\"answer\":\"...\"}.", canonical)
        answer=str(obj.get("answer",""))
        import re
        if sorted(re.findall(r"[\d,.]+", answer)) == sorted(re.findall(r"[\d,.]+", canonical)) and len(answer)<350:
            return answer
    except Exception:
        pass
    return canonical

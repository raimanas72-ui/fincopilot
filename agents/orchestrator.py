"""Orchestrator: closed intent routing; never interprets SQL from an LLM."""
import re
from database import audit, question_result
from agents.reporting_agent import answer
from agents.briefing_agent import generate, spoken_summary
from agents.receivables_agent import customer_balances, reminder, resolve_customer
from services.llm import classify


def question(text, month, opening_cash=0.0):
    """Text -> permitted intent -> fixed query -> spoken-answer text."""
    intent=classify(text)
    if intent == "monthly_sales":
        from agents.sales_advisor import sales_review
        result, response = sales_review(month)
    elif intent == "daily_briefing":
        alerts = generate(opening_cash)
        result = {"alerts": alerts[:5], "opening_cash": float(opening_cash)}
        response = spoken_summary(alerts)
    elif intent == "receivables_top":
        frame = customer_balances().head(3)
        result = {"customers": frame[["customer", "outstanding_balance", "transaction_ids"]].to_dict("records")}
        response = ("The customers with the largest outstanding balances are " +
                    "; ".join(f"{row.customer}, ₹{row.outstanding_balance:,.2f}" for _, row in frame.iterrows()) + ".") if not frame.empty else "No customers have an outstanding balance."
    elif intent == "receivables_reminder":
        match = re.match(r"^\s*draft (?:a |an )?(?:payment )?reminder for\s+(.+?)\s*[.?!]?\s*$", text, re.I)
        balances = customer_balances()
        # A multilingual request can mention an exact existing party name.
        # Ambiguous or absent names still require explicit selection.
        names = [name for name in balances.customer.tolist() if re.search(r"(?<!\w)"+re.escape(str(name))+r"(?!\w)",text,re.I)]
        requested_name = match.group(1).strip(" .?!") if match else (names[0] if len(names)==1 else None)
        if requested_name:
            try:
                customer = resolve_customer(requested_name, balances)
                draft = reminder(customer)
                result = {"customer": customer["customer"], "outstanding_balance": customer["outstanding_balance"],
                          "transaction_ids": customer["transaction_ids"], "draft": draft}
                response = f"I prepared a reminder for {customer['customer']}. Please review and copy the draft on screen."
            except ValueError as exc:
                result = {"message": str(exc)}
                response = str(exc)
        else:
            result = {"message": "Say: Draft a reminder for an exact customer name shown on the Receivables page."}
            response = result["message"]
    else:
        result=question_result(intent,month)
        response=answer(intent,result)
    ids=set()
    def collect(value):
        if isinstance(value,dict):
            for key,item in value.items():
                if key in ('transaction_ids','sale_ids','payment_ids') and isinstance(item,list):
                    ids.update(i for i in item if isinstance(i,int) and not isinstance(i,bool) and i>0)
                else: collect(item)
        elif isinstance(value,list):
            for item in value: collect(item)
    collect(result)
    audit("voice_question",intent,{"intent":intent,"month":month,"source_transaction_ids":sorted(ids)})
    return {"intent":intent,"result":result,"answer":response}

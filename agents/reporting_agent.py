"""Reporting agent: structured query output -> short verified sentence."""
from services.llm import phrase  # Retained for callers that patch the legacy hook.


def answer(intent,result):
    """Return the verified deterministic sentence without a second model call."""
    if intent=="monthly_sales":
        sentence=f"Sales in {result['month']} were ₹{result['sales_inr']:,.2f}."
    elif intent=="monthly_expenses":
        top=result["top_expense_categories"]
        categories=", ".join(f"{x['item']} ₹{x['amount']:,.2f}" for x in top) or "none recorded"
        sentence=f"Purchases and expenses in {result['month']} were ₹{result['expenses_inr']:,.2f}. Top expense categories: {categories}."
    elif intent=="outstanding_dues":
        sentence=f"Outstanding customer dues are ₹{result['customer_dues_inr']:,.2f}."
    elif intent=="cash_flow_summary":
        sentence=f"In {result['month']}, cash inflows were ₹{result['inflows_inr']:,.2f}, outflows ₹{result['outflows_inr']:,.2f}, and net cash flow ₹{result['net_inr']:,.2f}."
    elif intent=="gstr2b_reconciliation_status":
        sentence=f"The latest offline review has {result['unmatched_invoices']} unmatched invoices." if "unmatched_invoices" in result else result["message"]+"."
    else:
        sentence=result["message"]
    return sentence

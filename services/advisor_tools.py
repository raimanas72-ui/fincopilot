"""Read-only, account-scoped financial facts and explicitly bounded scenarios.

Amounts are decimal rupees represented as strings in responses. Model text is
never treated as SQL, and the authenticated business is never an argument.
"""
from collections import defaultdict
from datetime import date, timedelta
from decimal import Decimal, InvalidOperation, ROUND_HALF_UP
from pathlib import Path
import sqlite3
from contextlib import closing

import database
from services.business_context import business_id

CENT = Decimal('0.01')
ZERO = Decimal('0.00')


def money(value):
    try:
        result = Decimal(str(value))
        if not result.is_finite():
            raise ValueError('Amount must be finite')
        return result.quantize(CENT, rounding=ROUND_HALF_UP)
    except (InvalidOperation, TypeError):
        raise ValueError('Invalid amount') from None


def _rows():
    account = business_id()
    uri = Path(database.DB_PATH).resolve().as_uri() + '?mode=ro'
    with closing(sqlite3.connect(uri, uri=True)) as conn:
        conn.row_factory = sqlite3.Row
        rows = conn.execute('SELECT id,date,type,party,item,quantity,amount,payment_mode,status FROM transactions WHERE business_id=? ORDER BY date,id', (account,)).fetchall()
    return [dict(row) for row in rows]


def _period(rows, start, end):
    start, end = date.fromisoformat(start), date.fromisoformat(end)
    if start > end:
        raise ValueError('Start date must not be after end date')
    return [r for r in rows if start.isoformat() <= r['date'] <= end.isoformat()]


def _summary(rows):
    sums = dict.fromkeys(('sales', 'customer_receipts', 'cash_inflows', 'purchases', 'expenses', 'cash_outflows'), ZERO)
    for row in rows:
        amount = money(row['amount'])
        kind = row['type']
        if kind == 'sale': sums['sales'] += amount
        if kind == 'customer_payment': sums['customer_receipts'] += amount
        if kind == 'purchase': sums['purchases'] += amount
        if kind == 'expense': sums['expenses'] += amount
        if (kind == 'sale' and row['status'] == 'paid') or kind == 'customer_payment': sums['cash_inflows'] += amount
        if (kind in ('purchase', 'expense') and row['status'] == 'paid') or kind == 'supplier_payment': sums['cash_outflows'] += amount
    sums['net_cash_movement'] = sums['cash_inflows'] - sums['cash_outflows']
    return {key: str(value) for key, value in sums.items()}


def _evidence(ids, limit=250):
    return {'transaction_ids': ids[:limit], 'transaction_count': len(ids), 'truncated': len(ids)>limit}


def period_summary(start, end):
    rows = _period(_rows(), start, end)
    return {'tool': 'period_summary', 'period': {'start': start, 'end': end}, 'facts_rupees': _summary(rows),
            'evidence': _evidence([r['id'] for r in rows]), 'assumptions': [],
            'limitations': ['Only recorded transactions are included.', 'Sales are not cash receipts; purchases are not necessarily cost of goods sold.', 'No opening cash balance is inferred.']}


def compare_periods(start, end, comparison_start, comparison_end):
    current = period_summary(start, end)
    previous = period_summary(comparison_start, comparison_end)
    changes = {k: str(money(current['facts_rupees'][k]) - money(previous['facts_rupees'][k])) for k in current['facts_rupees']}
    return {'tool': 'compare_periods', 'current': current, 'comparison': previous, 'changes_rupees': changes,
            'assumptions': [], 'limitations': ['Changes reflect recorded entries, not verified completeness or accounting profit.']}


def customer_dues(as_of=None, sort_by='outstanding'):
    if sort_by not in ('outstanding', 'overdue'): raise ValueError('Invalid balance ranking')
    today = date.fromisoformat(as_of) if as_of else date.today()
    rows = [r for r in _rows() if r['date'] <= today.isoformat()]
    sales, payments = defaultdict(list), defaultdict(lambda: ZERO)
    payment_ids = defaultdict(list)
    for row in rows:
        if row['type'] == 'sale' and row['status'] == 'unpaid': sales[row['party']].append(row)
        elif row['type'] == 'customer_payment':
            payments[row['party']] += money(row['amount']); payment_ids[row['party']].append(row['id'])
    customers = []
    for party, entries in sales.items():
        remaining_payment = payments[party]; total = ZERO; overdue = ZERO; ids = []
        for row in entries:
            amount = money(row['amount']); paid = min(amount, remaining_payment)
            remaining_payment -= paid; outstanding = amount - paid
            if outstanding > 0:
                total += outstanding; ids.append(row['id'])
                if date.fromisoformat(row['date']) + timedelta(days=30) < today: overdue += outstanding
        if total:
            customers.append({'customer': party, 'outstanding_rupees': str(total), 'overdue_rupees': str(overdue),
                              'sale_ids': ids[:20], 'sale_count':len(ids), 'sale_ids_truncated':len(ids)>20,
                              'payment_ids': payment_ids[party][:20], 'payment_count':len(payment_ids[party]),
                              'payment_ids_truncated':len(payment_ids[party])>20})
    field = 'overdue_rupees' if sort_by == 'overdue' else 'outstanding_rupees'
    customers.sort(key=lambda r: (-money(r[field]), r['customer']))
    return {'tool': 'customer_dues', 'as_of': today.isoformat(), 'total_rupees': str(sum((money(c['outstanding_rupees']) for c in customers), ZERO)),
            'overdue_rupees': str(sum((money(c['overdue_rupees']) for c in customers), ZERO)), 'customers': customers[:250],
            'customer_count':len(customers), 'customers_truncated':len(customers)>250,
            'assumptions': ['Recorded customer payments are allocated oldest first; credit sales are due after 30 days.'],
            'limitations': ['Unrecorded payments or credit sales are not reflected.', 'Overpayments are not carried between customers.']}


def affordability(cash=None, commitments=None, reserve=None, purchase=None):
    values = {'cash': cash, 'commitments': commitments, 'reserve': reserve, 'purchase': purchase}
    missing = [k for k, v in values.items() if v is None]
    if missing:
        return {'tool': 'affordability', 'missing': missing, 'facts_rupees': {}, 'assumptions': [],
                'limitations': ['Missing amounts are unknown, not zero.']}
    amounts = {k: money(v) for k, v in values.items()}
    if any(v < 0 for v in amounts.values()): raise ValueError('Amounts must be non-negative')
    available = amounts['cash'] - amounts['commitments'] - amounts['reserve']
    return {'tool': 'affordability', 'missing': [], 'inputs_rupees': {k: str(v) for k,v in amounts.items()},
            'facts_rupees': {'available_after_commitments_and_reserve': str(available), 'after_purchase': str(available - amounts['purchase'])},
            'assumptions': ['All inputs are user-supplied assumptions, not verified ledger balances.'],
            'limitations': ['This scenario is not a guarantee and excludes unknown obligations.']}


def unit_margin(price=None, cost=None, discount_percent=None):
    values = {'price': price, 'cost': cost, 'discount_percent': discount_percent}
    missing = [k for k,v in values.items() if v is None]
    if missing: return {'tool': 'unit_margin', 'missing': missing, 'limitations': ['Cost and discount must be supplied; purchases are not automatically cost of goods sold.']}
    p, c, d = (money(values[k]) for k in ('price', 'cost', 'discount_percent'))
    if p < 0 or c < 0 or not ZERO <= d <= Decimal('100'): raise ValueError('Invalid price, cost or discount')
    net = (p * (Decimal('1') - d / 100)).quantize(CENT, rounding=ROUND_HALF_UP)
    return {'tool': 'unit_margin', 'missing': [], 'inputs': {k: str(v) for k,v in values.items()},
            'facts_rupees': {'discounted_price': str(net), 'unit_margin': str(net-c)},
            'assumptions': ['Price, cost and discount are user-supplied.'], 'limitations': ['Excludes other costs and taxes.']}


def delayed_payment(opening_cash=None, inflows=None, outflows=None, delayed_receipts=None):
    values = {'opening_cash': opening_cash, 'inflows': inflows, 'outflows': outflows, 'delayed_receipts': delayed_receipts}
    missing = [k for k,v in values.items() if v is None]
    if missing: return {'tool': 'delayed_payment', 'missing': missing, 'limitations': ['Missing inputs are unknown.']}
    values = {k: money(v) for k,v in values.items()}
    if any(v < 0 for v in values.values()) or values['delayed_receipts'] > values['inflows']: raise ValueError('Invalid cash scenario inputs')
    baseline = values['opening_cash'] + values['inflows'] - values['outflows']
    return {'tool': 'delayed_payment', 'missing': [], 'inputs_rupees': {k:str(v) for k,v in values.items()},
            'facts_rupees': {'baseline_closing_cash': str(baseline), 'closing_cash_with_delayed_receipts': str(baseline-values['delayed_receipts'])},
            'assumptions': ['Amounts and delay are user-supplied for the scenario period.'], 'limitations': ['This is a scenario, not a guaranteed forecast.']}


def completeness():
    rows = _rows()
    return {'tool': 'completeness', 'facts': {'record_count': len(rows), 'opening_cash_known': False, 'inventory_cost_known': False},
            'evidence': _evidence([r['id'] for r in rows]), 'assumptions': [],
            'limitations': ['Completeness cannot be established from ledger entries alone.', 'Opening balance and inventory costs require user information.']}


TOOLS = {'period_summary': period_summary, 'compare_periods': compare_periods, 'customer_dues': customer_dues,
         'affordability': affordability, 'unit_margin': unit_margin, 'delayed_payment': delayed_payment,
         'completeness': completeness}

def _retail_dispatch(name, **arguments):
    business_id()
    from services.advisor_retail_tools import RETAIL_TOOLS
    return RETAIL_TOOLS[name](**arguments)

from functools import partial
for _name in ('dues','sales_vs_cash','allocation','affordability','discount','period_compare','expenses','profit','late_receipts','supplier_due','cash_runway','duplicates'):
    TOOLS['read_only_'+_name]=partial(_retail_dispatch,'read_only_'+_name)


def run(name, arguments):
    if not isinstance(arguments, dict) or 'business_id' in arguments: raise ValueError('Invalid tool arguments')
    if name not in TOOLS:raise ValueError('Tool is not allowed')
    return TOOLS[name](**arguments)

"""Additional account-scoped, read-only retail calculations.

The ledger does not contain invoice allocations, supplier due dates, inventory
costs or verified cash balances. Explicit inputs are labelled as assumptions.
"""
from datetime import date
from decimal import Decimal, ROUND_HALF_UP
from services import advisor_tools as base


def result(tool, metrics=None, period=None, assumptions=None, limitations=None, ids=None, action='answer', **extra):
    base.business_id()
    unique_ids=list(dict.fromkeys(ids or []))
    return {'tool':tool,'action':action,'metrics':metrics or {},'period':period,
            'assumptions':assumptions or [],'limitations':limitations or [],
            'source_transaction_ids':unique_ids[:250],'source_transaction_count':len(unique_ids),
            'source_transaction_ids_truncated':len(unique_ids)>250,**extra}


def _id(value):
    if isinstance(value,bool) or not str(value).isdigit() or int(value)<1:raise ValueError('Invalid transaction ID')
    return int(value)


def _index(rows):
    return {_id(row['id']):row for row in rows}


def _lookup(index, value, kind=None):
    row=index.get(_id(value))
    if row is None or (kind and row['type']!=kind):raise ValueError('Transaction not found in this account')
    return row


def _positive(value):
    amount=base.money(value)
    if amount<=0:raise ValueError('Amount must be positive')
    return amount


def _nonnegative(value):
    amount=base.money(value)
    if amount<0:raise ValueError('Amount must be non-negative')
    return amount


def dues(allocations=None, records_complete=False, as_of=None, invoice_limit=250):
    """Review explicitly allocated receipts; never infer an invoice allocation."""
    if not isinstance(records_complete,bool):raise ValueError('Completeness confirmation must be boolean')
    if invoice_limit is not None and (isinstance(invoice_limit,bool) or not isinstance(invoice_limit,int) or not 1<=invoice_limit<=1000):raise ValueError('Invalid invoice limit')
    today=date.fromisoformat(as_of) if as_of else date.today()
    rows=[r for r in base._rows() if r['date']<=today.isoformat()]
    index=_index(rows)
    sales=[r for r in rows if r['type']=='sale' and r['status']=='unpaid']
    payments=[r for r in rows if r['type']=='customer_payment']
    applied={_id(r['id']):base.ZERO for r in sales}; allocated={_id(r['id']):base.ZERO for r in payments}
    for allocation in allocations or []:
        if not isinstance(allocation,dict) or set(allocation)!={'sale_id','payment_id','amount'}:raise ValueError('Invalid allocation')
        sale=_lookup(index,allocation['sale_id'],'sale');payment=_lookup(index,allocation['payment_id'],'customer_payment')
        if sale['status']!='unpaid' or sale['party'].casefold()!=payment['party'].casefold() or payment['date']<sale['date']:raise ValueError('Payment and invoice do not match')
        value=_positive(allocation['amount']); sid=_id(sale['id']);pid=_id(payment['id'])
        applied[sid]=applied.get(sid,base.ZERO)+value;allocated[pid]=allocated.get(pid,base.ZERO)+value
        if applied[sid]>base.money(sale['amount']) or allocated[pid]>base.money(payment['amount']):raise ValueError('Allocation exceeds sale or payment')
    unallocated=[r for r in payments if allocated[_id(r['id'])] < base.money(r['amount'])]
    open_invoices=[{'transaction_id':_id(r['id']),'customer':r['party'],'date':r['date'],
        'outstanding_inr':str(base.money(r['amount'])-applied[_id(r['id'])])} for r in sales if base.money(r['amount'])-applied[_id(r['id'])]>0]
    ids=[_id(r['id']) for r in sales+payments]
    limitations=['Only recorded credit sales and receipts are included.', 'The ledger does not store invoice-specific allocations.']
    if not records_complete:limitations.append('Completeness is unverified; no records do not prove no dues.')
    if unallocated:
        uncertain={r['party'].casefold() for r in unallocated}
        for invoice in open_invoices:
            if invoice['customer'].casefold() in uncertain:
                invoice['before_unallocated_receipts_inr']=invoice['outstanding_inr']
                invoice['outstanding_inr']=None
        return result('dues',{'outstanding_total_inr':None}, {'as_of':today.isoformat()},limitations=limitations,ids=ids,
            action='clarify',missing_field='receipt_allocations',open_invoices=open_invoices[:invoice_limit],open_invoice_count=len(open_invoices),
            open_invoices_truncated=invoice_limit is not None and len(open_invoices)>invoice_limit,
            unallocated_payment_ids=[_id(r['id']) for r in unallocated[:250]],unallocated_payment_count=len(unallocated),unallocated_payment_ids_truncated=len(unallocated)>250)
    total=sum((base.money(r['outstanding_inr']) for r in open_invoices),base.ZERO)
    if not sales and not records_complete:
        return result('dues',{'outstanding_total_inr':None,'recorded_total_inr':'0.00'}, {'as_of':today.isoformat()},limitations=limitations,ids=ids,action='clarify',missing_field='record_completeness',open_invoices=[],open_invoice_count=0,open_invoices_truncated=False)
    return result('dues',{'outstanding_total_inr':str(total)}, {'as_of':today.isoformat()},
        assumptions=['Record completeness confirmed by the owner.'] if records_complete else [],limitations=limitations,ids=ids,open_invoices=open_invoices[:invoice_limit],open_invoice_count=len(open_invoices),open_invoices_truncated=invoice_limit is not None and len(open_invoices)>invoice_limit)


def allocation(customer=None, payment_amount=None, selected_invoice_id=None, allocations=None, as_of=None):
    """Preview a proposed receipt against an existing sale; never save it."""
    rows=base._rows(); index=_index(rows)
    if selected_invoice_id is not None:_lookup(index,selected_invoice_id,'sale')
    review=dues(allocations=allocations,as_of=as_of,invoice_limit=None)
    if review.get('missing_field')=='receipt_allocations':
        return result('allocation',period=review['period'],limitations=review['limitations'],ids=review['source_transaction_ids'],action='clarify',missing_field='receipt_allocations',open_invoices=review['open_invoices'][:250],open_invoice_count=len(review['open_invoices']),open_invoices_truncated=len(review['open_invoices'])>250,source_transaction_count=review['source_transaction_count'],source_transaction_ids_truncated=review['source_transaction_ids_truncated'])
    invoices=review['open_invoices']
    if customer:
        invoices=[r for r in invoices if r['customer'].casefold()==str(customer).strip().casefold()]
        if not invoices:raise ValueError('Customer or open invoice not found in this account')
    invoice_details={'open_invoices':invoices[:250],'open_invoice_count':len(invoices),'open_invoices_truncated':len(invoices)>250}
    if not customer:return result('allocation',period=review['period'],limitations=['Preview only; no transaction is saved.'],ids=review['source_transaction_ids'],action='clarify',missing_field='customer',source_transaction_count=review['source_transaction_count'],source_transaction_ids_truncated=review['source_transaction_ids_truncated'],**invoice_details)
    if selected_invoice_id is None:return result('allocation',period=review['period'],limitations=['Preview only; no transaction is saved.'],ids=[r['transaction_id'] for r in invoices],action='clarify',missing_field='selected_invoice',**invoice_details)
    chosen=next((r for r in invoices if r['transaction_id']==_id(selected_invoice_id)),None)
    if chosen is None:raise ValueError('Customer or open invoice not found in this account')
    if payment_amount is None:return result('allocation',period=review['period'],limitations=['Preview only; no transaction is saved.'],ids=[chosen['transaction_id']],action='clarify',missing_field='payment_amount',**invoice_details)
    proposed=_positive(payment_amount); before=base.money(chosen['outstanding_inr'])
    if proposed>before:return result('allocation',{'excess_inr':str(proposed-before)},review['period'],['Proposed amount supplied by the owner.'],['Preview only; no transaction is saved.'],[chosen['transaction_id']],action='clarify',missing_field='excess_payment_allocation',**invoice_details)
    return result('allocation',{'selected_invoice':chosen['transaction_id'],'outstanding_before_inr':str(before),'outstanding_after_inr':str(before-proposed)},review['period'],['Proposed amount supplied by the owner.'],['Preview only; use the existing transaction review and confirmation flow to save.'],[chosen['transaction_id']],**invoice_details)


def sales_vs_cash(start,end,prior_receipt_ids=None):
    rows=base._period(base._rows(),start,end); index=_index(rows)
    receipts=[r for r in rows if r['type']=='customer_payment']
    if prior_receipt_ids is not None and not isinstance(prior_receipt_ids,(list,tuple)):raise ValueError('Receipt IDs must be a list')
    prior=[] if prior_receipt_ids is None else [_lookup(index,x,'customer_payment') for x in prior_receipt_ids]
    if len({_id(r['id']) for r in prior})!=len(prior):raise ValueError('Duplicate receipt ID')
    summary=base._summary(rows)
    metrics={'sales_inr':summary['sales'],'prior_receipts_inr':str(sum((base.money(r['amount']) for r in prior),base.ZERO)) if prior_receipt_ids is not None or not receipts else None,'cash_movement_inr':summary['net_cash_movement']}
    return result('sales_vs_cash',metrics,{'start':start,'end':end},['Prior-balance receipt labels are supplied by the owner.'] if prior_receipt_ids is not None else [],['Sales are distinct from receipts; unlabelled customer payments cannot be attributed to earlier sales.','Recorded movement does not establish an opening or closing cash balance.'],[_id(r['id']) for r in rows],action='clarify' if metrics['prior_receipts_inr'] is None else 'answer',**({'missing_field':'prior_receipt_ids'} if metrics['prior_receipts_inr'] is None else {}))


def comparison(start,end,comparison_start,comparison_end,kind='sale'):
    if kind not in ('sale','expense'):raise ValueError('Invalid comparison type')
    rows=base._rows(); current=base._period(rows,start,end); previous=base._period(rows,comparison_start,comparison_end)
    def included(r):return r['type']==kind and (kind!='expense' or r['status']=='paid')
    a=sum((base.money(r['amount']) for r in previous if included(r)),base.ZERO)
    b=sum((base.money(r['amount']) for r in current if included(r)),base.ZERO)
    percent=str(((b-a)/a*100).quantize(base.CENT,rounding=ROUND_HALF_UP)) if a else None
    selected=[r for r in previous+current if included(r)]
    return result('expenses' if kind=='expense' else 'period_compare',{'prior_period_inr':str(a),'current_period_inr':str(b),'change_inr':str(b-a),'percentage_change':percent},
        {'start':start,'end':end,'comparison_start':comparison_start,'comparison_end':comparison_end},limitations=(['Percentage is undefined for a zero baseline.'] if not a else ['Only recorded transactions are included.'])+(['Only paid expenses are compared.'] if kind=='expense' else []),ids=[_id(r['id']) for r in selected])


def profit(start,end,cost_of_goods_sold=None,records_complete=None):
    rows=base._period(base._rows(),start,end); selected=[r for r in rows if r['type'] in ('sale','expense')]
    if records_complete is not True or cost_of_goods_sold is None:
        return result('profit',period={'start':start,'end':end},limitations=['Purchases are not automatically cost of goods sold; inventory cost and completeness are unknown.'],ids=[_id(r['id']) for r in selected],action='clarify',missing_field='complete_cost_and_stock_records')
    cogs=_nonnegative(cost_of_goods_sold); sales=sum((base.money(r['amount']) for r in selected if r['type']=='sale'),base.ZERO);expenses=sum((base.money(r['amount']) for r in selected if r['type']=='expense'),base.ZERO)
    return result('profit',{'estimated_operating_result_inr':str(sales-cogs-expenses)}, {'start':start,'end':end},['Cost of goods sold and completeness are supplied by the owner, not verified by the ledger.'],['Estimate only; not accounting or taxable profit.'],[_id(r['id']) for r in selected])


def supplier_due(as_of=None,due_dates=None):
    today=date.fromisoformat(as_of) if as_of else date.today(); rows=[r for r in base._rows() if r['date']<=today.isoformat()]; index=_index(rows)
    bills=[r for r in rows if r['type']=='purchase' and r['status']=='unpaid']; dates={}
    if due_dates is not None and not isinstance(due_dates,dict):raise ValueError('Due dates must be a mapping')
    for key,value in (due_dates or {}).items():
        bill=_lookup(index,key,'purchase')
        if bill['status']!='unpaid':raise ValueError('Transaction is not an unpaid supplier purchase')
        dates[_id(key)]=date.fromisoformat(str(value))
        if dates[_id(key)]<date.fromisoformat(bill['date']):raise ValueError('Due date cannot precede the purchase date')
    if any(r['type']=='supplier_payment' for r in rows):
        return result('supplier_due',period={'as_of':today.isoformat()},limitations=['Supplier payments are not allocated to individual purchases in the ledger.'],ids=[_id(r['id']) for r in bills],action='clarify',missing_field='supplier_payment_allocations')
    if not bills:return result('supplier_due',{'overdue_total_inr':None,'oldest_overdue_supplier':None},{'as_of':today.isoformat()},limitations=['No recorded bills do not prove a verified zero.'],action='clarify',missing_field='record_completeness')
    if any(_id(r['id']) not in dates for r in bills):return result('supplier_due',period={'as_of':today.isoformat()},limitations=['Due dates are not stored in the ledger.'],ids=[_id(r['id']) for r in bills],action='clarify',missing_field='supplier_due_dates')
    overdue=[r for r in bills if dates[_id(r['id'])]<today];overdue.sort(key=lambda r:(dates[_id(r['id'])],_id(r['id'])))
    return result('supplier_due',{'overdue_total_inr':str(sum((base.money(r['amount']) for r in overdue),base.ZERO)),'oldest_overdue_supplier':overdue[0]['party'] if overdue else None},{'as_of':today.isoformat()},['Due dates are supplied by the owner.'],['Priority uses date only; disputes and terms are not verified.'],[_id(r['id']) for r in bills])


def cash_runway(cash=None,weekly_outflow=None):
    if cash is None or weekly_outflow is None:return result('cash_runway',limitations=['Cash and weekly outflow are unknown until supplied.'],action='clarify',missing_field='cash_balance' if cash is None else 'weekly_outflow')
    balance=_nonnegative(cash);outflow=_nonnegative(weekly_outflow)
    weeks=str((balance/outflow).quantize(base.CENT,rounding=ROUND_HALF_UP)) if outflow else None
    return result('cash_runway',{'runway_weeks_at_historic_outflow':weeks},assumptions=['Cash and historic weekly outflow are supplied by the owner.'],limitations=['Historic outflow is not a forecast.' if outflow else 'Cannot divide by zero; missing expenses may exist.'])


def duplicates(transaction_ids=None):
    rows=base._rows(); index=_index(rows)
    if transaction_ids is None:
        sales=[r for r in rows if r['type']=='sale']; pairs=[];seen={}
        for r in sales:
            key=(r['date'],r['party'],base.money(r['amount']))
            if key in seen:pairs.append([seen[key],_id(r['id'])])
            else:seen[key]=_id(r['id'])
        return result('duplicates',{'possible_duplicate':bool(pairs),'pairs':pairs[:100]},limitations=['Matching date, party and amount is only a review flag; never delete automatically.'],ids=[v for pair in pairs[:100] for v in pair])
    if not isinstance(transaction_ids,(list,tuple)) or len(transaction_ids)!=2 or len(set(map(_id,transaction_ids)))!=2:raise ValueError('Select two distinct transaction IDs')
    x,y=(_lookup(index,id_,'sale') for id_ in transaction_ids)
    same=(x['date'],x['party'],base.money(x['amount']))==(y['date'],y['party'],base.money(y['amount']))
    return result('duplicates',{'possible_duplicate':same},limitations=['Matching date, party and amount is only a review flag; never delete automatically.'],ids=[_id(x['id']),_id(y['id'])])


def affordability(cash=None,commitments=None,reserve=None,purchase=None):
    original=base.affordability(cash,commitments,reserve,purchase)
    if original['missing']:
        return result('affordability',assumptions=original['assumptions'],limitations=original['limitations'],action='clarify',missing_field=original['missing'][0],missing=original['missing'])
    return result('affordability',{'headroom_after_purchase_and_reserve_inr':original['facts_rupees']['after_purchase']},assumptions=original['assumptions'],limitations=original['limitations'])


def discount(price=None,cost=None,discount_percent=None):
    original=base.unit_margin(price,cost,discount_percent)
    if original['missing']:
        names={'cost':'unit_cost','price':'listing_price','discount_percent':'discount_percent'}
        return result('discount',limitations=original['limitations'],action='clarify',missing_field=names[original['missing'][0]])
    return result('discount',{'discounted_price_inr':original['facts_rupees']['discounted_price'],'contribution_before_other_costs_inr':original['facts_rupees']['unit_margin']},assumptions=original['assumptions'],limitations=original['limitations'])


def late_receipts(opening_cash=None,expected_receipts=None,upcoming_payments=None):
    if opening_cash is None or expected_receipts is None or upcoming_payments is None:
        missing='cash_balance' if opening_cash is None else 'expected_receipts' if expected_receipts is None else 'upcoming_payments'
        return result('late_receipts',limitations=['Missing inputs are unknown.'],action='clarify',missing_field=missing)
    original=base.delayed_payment(opening_cash,expected_receipts,upcoming_payments,expected_receipts)
    return result('late_receipts',{'on_time_period_end_inr':original['facts_rupees']['baseline_closing_cash'],'delayed_period_end_inr':original['facts_rupees']['closing_cash_with_delayed_receipts']},assumptions=original['assumptions'],limitations=['Scenario, not prediction; intra-period timing is not modelled.'])


RETAIL_TOOLS={'read_only_dues':dues,'read_only_sales_vs_cash':sales_vs_cash,'read_only_allocation':allocation,
 'read_only_affordability':affordability,'read_only_discount':discount,
 'read_only_period_compare':comparison,'read_only_expenses':lambda **kw:comparison(kind='expense',**kw),
 'read_only_profit':profit,'read_only_late_receipts':late_receipts,'read_only_supplier_due':supplier_due,
 'read_only_cash_runway':cash_runway,'read_only_duplicates':duplicates}

"""Integrate fictional retail dataset without touching application databases."""
import argparse
import collections
import csv
import hashlib
import json
import re
import sys
from decimal import Decimal, ROUND_HALF_UP
from datetime import date, timedelta
from pathlib import Path
from unittest.mock import patch

ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
SOURCE=ROOT/'FinCopilot_retail_advisor_dataset_v0.2.0'/'retail_advisor_dataset'/'data'
DERIVED=ROOT/'data'/'advisor_datasets'/'retail_v0.2.1'
CONVERTED=ROOT/'data'/'advisor_datasets'/'retail_v0.2.1_converted'
SPLITS=('train','validation','test')
CORRECTED={
 'en':'Customers still have unpaid bills; what do they owe together?',
 'hi':'ग्राहकों के बिल बकाया हैं; कुल कितना बकाया है?',
 'kn':'ಗ್ರಾಹಕರ ಬಿಲ್ ಬಾಕಿಯಿದೆ; ಒಟ್ಟಿಗೆ ಎಷ್ಟು ಬಾಕಿ?'}
MAPPING={'dues':'customer_dues', 'sales_vs_cash':'period_summary', 'affordability':'affordability',
         'discount':'unit_margin', 'period_compare':'compare_periods', 'expenses':'compare_periods',
         'late_receipts':'delayed_payment'}
CURRENT_MAPPING={
 'dues':('partial','read_only_dues','Explicit receipt allocations are owner supplied; empty records cannot prove a zero balance.'),
 'sales_vs_cash':('partial','read_only_sales_vs_cash','Prior-balance classification is supplied by the owner; the ledger does not link payments to invoices.'),
 'allocation':('partial','read_only_allocation','The ledger uses sale transaction IDs rather than invoice numbers and does not store invoice-specific receipt allocations.'),
 'affordability':('partial','read_only_affordability','Cash snapshot, commitments, reserve and purchase quote are assumptions, not ledger transaction IDs.'),
 'discount':('partial','read_only_discount','Unit costs and selling prices are supplied inputs; the ledger does not store unit-cost records.'),
 'period_compare':('full','read_only_period_compare','Account-scoped recorded sales, difference and percentage; zero baseline yields unknown percentage.'),
 'expenses':('full','read_only_expenses','Account-scoped recorded expenses, difference and percentage; zero baseline yields unknown percentage.'),
 'profit':('partial','read_only_profit','COGS and stock completeness are owner supplied; the ledger has no verified inventory/COGS records.'),
 'late_receipts':('partial','read_only_late_receipts','Cash and expected receipts are user-supplied scenario inputs, not verified ledger snapshots.'),
 'supplier_due':('partial','read_only_supplier_due','Due dates are owner supplied; the ledger lacks due dates and supplier-payment invoice allocations.'),
 'cash_runway':('partial','read_only_cash_runway','Cash and weekly outflow must be supplied; they are not verified ledger snapshots.'),
 'duplicates':('full','read_only_duplicates','Read-only review flag compares account-scoped sale date, party and amount.')}


def current_mapping_info(tool):
    family=tool.removeprefix('read_only_')
    if family not in CURRENT_MAPPING:return {'status':'missing','dataset_tool':tool,'app_tool':None,'reason':'No permitted equivalent.'}
    status,name,reason=CURRENT_MAPPING[family]
    return {'status':status,'dataset_tool':tool,'app_tool':name,'reason':reason}


def read(root, split):
    return [json.loads(line) for line in (root/(split+'.jsonl')).read_text(encoding='utf-8').splitlines() if line]


def digest(path): return hashlib.sha256(path.read_bytes()).hexdigest()


def derive():
    if DERIVED.exists(): raise SystemExit('Derived version already exists. Preserve it; choose a new version for further changes.')
    manifest=json.loads((SOURCE/'manifest.json').read_text(encoding='utf-8'))
    for filename,sha in manifest['sha256'].items():
        if digest(SOURCE/filename)!=sha: raise ValueError('Original package checksum mismatch: '+filename)
    DERIVED.mkdir(parents=True)
    affected=set(); changed=0
    for split in SPLITS:
        rows=read(SOURCE,split)
        for row in rows:
            invoices=[r for r in row['initial_records'] if r['kind']=='unpaid_invoice']
            if row['template_id']=='dues-3' and len({record.get('party') for record in invoices})!=2:
                row['turns'][0]['text']=CORRECTED[row['language']]
                affected.add(row['scenario_group']); changed+=1
        (DERIVED/(split+'.jsonl')).write_text(''.join(json.dumps(r,ensure_ascii=False)+'\n' for r in rows),encoding='utf-8')
    with (SOURCE/'scenario_index.csv').open(encoding='utf-8',newline='') as inp, (DERIVED/'scenario_index.csv').open('w',encoding='utf-8',newline='') as out:
        reader=csv.DictReader(inp); writer=csv.DictWriter(out,fieldnames=reader.fieldnames); writer.writeheader()
        for row in reader:
            if row['scenario_group'] in affected: row['question_en']=CORRECTED['en']
            writer.writerow(row)
    manifest['version']='0.2.1'; manifest['derived_from']='0.2.0'; manifest['changes']={'dues_question_count_corrections':changed,'affected_scenario_groups':len(affected)}
    manifest['sha256']={filename:digest(DERIVED/filename) for filename in manifest['sha256']}
    (DERIVED/'manifest.json').write_text(json.dumps(manifest,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
    (DERIVED/'CHANGELOG.md').write_text('# v0.2.1\n\nCorrects the dues-3 question in '+str(changed)+' language rows ('+str(len(affected))+' scenarios): each fixture has three unpaid invoices, but the original question claimed two customers. Wording now asks about customers without asserting a count. Calculations, evidence, scenario IDs and split membership are unchanged. Translations remain drafts. Original v0.2.0 package remains untouched.\n',encoding='utf-8')
    print(f'Created {DERIVED}: {changed} question rows corrected in {len(affected)} groups.')


def convert_row(row):
    """Emit one example per assistant turn; no future facts or answer keys in prompts."""
    turns=row['turns']; initial=row['initial_records']
    initial_ids={r['id'] for r in initial}
    later=[r for r in row['transactions_and_facts'] if r['id'] not in initial_ids]
    if later and (len(turns)!=4 or any(r.get('source')!='owner_follow_up' for r in later)):
        raise ValueError('Follow-up facts lack an attributable later owner turn: '+row['id'])
    messages=[{'role':'system','content':'You are a local retail finance advisor. Use only the available fictional records; ask for missing information. Do not save transactions or send messages.'}]
    examples=[]; user_count=0
    for turn in turns:
        if turn['role']=='user':
            user_count+=1
            content=turn['text']
            if user_count==1: content+='\nAvailable fictional records: '+json.dumps(initial,ensure_ascii=False,sort_keys=True)
            elif user_count==2 and later: content+='\nNew owner-supplied records: '+json.dumps(later,ensure_ascii=False,sort_keys=True)
            messages.append({'role':'user','content':content})
        elif turn['role']=='assistant':
            if user_count not in (1,2): raise ValueError('Unsupported conversation order: '+row['id'])
            stage='initial' if user_count==1 else 'after_follow_up'
            trace=next((t for t in row['tool_trace'] if t['stage']==stage),None)
            examples.append({'case_id':row['id'],'scenario_group':row['scenario_group'],'language':row['language'],
                'family':row['family'],'stage':stage,'review_status':'draft',
                'prompt':[dict(m) for m in messages], 'completion':turn['text'],
                'expected_action':turn.get('action'), 'expected_tool_trace':trace,
                'mapping':mapping_info(row['tool_name'])})
            messages.append({'role':'assistant','content':turn['text']})
        else: raise ValueError('Unsupported role')
    return examples


def mapping_info(tool):
    family=tool.removeprefix('read_only_')
    if family not in MAPPING:
        return {'status':'unsupported','dataset_tool':tool,'app_tool':None,'reason':'No equivalent allowlisted advisor tool.'}
    caveat={'dues':'App uses FIFO payments by party; dataset may specify invoice allocations and unknown completeness.',
            'period_compare':'App returns absolute change, not percentage change.',
            'expenses':'App returns expense change, not percentage change.',
            'late_receipts':'App accepts scenario inputs; expected inflows and all-delayed assumptions must be explicitly mapped.',
            'affordability':'Dataset cash snapshots and commitments become supplied scenario inputs, not verified app ledger balances.',
            'sales_vs_cash':'Dataset summary fixtures are not complete historical ledgers.'}.get(family,'Dataset unit cost must be supplied; missing values remain unknown.')
    return {'status':'partial','dataset_tool':tool,'app_tool':MAPPING[family],'reason':caveat}


def convert():
    if CONVERTED.exists(): raise SystemExit('Converted version exists; preserve it or choose a new version.')
    CONVERTED.mkdir(parents=True)
    counts={}
    for split in SPLITS:
        examples=[e for row in read(DERIVED,split) for e in convert_row(row)]
        (CONVERTED/(split+'.jsonl')).write_text(''.join(json.dumps(e,ensure_ascii=False)+'\n' for e in examples),encoding='utf-8')
        counts[split]=len(examples)
    info={'source_version':'0.2.1','source_manifest_sha256':digest(DERIVED/'manifest.json'), 'counts':counts,
          'review_status':'draft; not approved for production training',
          'files':{s+'.jsonl':digest(CONVERTED/(s+'.jsonl')) for s in SPLITS}}
    (CONVERTED/'manifest.json').write_text(json.dumps(info,indent=2)+'\n',encoding='utf-8')
    print(json.dumps(info,indent=2))


def verify_converted():
    manifest=json.loads((CONVERTED/'manifest.json').read_text(encoding='utf-8'))
    if manifest['source_manifest_sha256']!=digest(DERIVED/'manifest.json'):raise ValueError('Converted source manifest mismatch')
    for split in SPLITS:
        path=CONVERTED/(split+'.jsonl')
        if digest(path)!=manifest['files'][path.name]:raise ValueError('Converted checksum mismatch: '+split)
        converted=read(CONVERTED,split)
        expected=[e for row in read(DERIVED,split) for e in convert_row(row)]
        if converted!=expected or len(converted)!=manifest['counts'][split]:raise ValueError('Converted content mismatch: '+split)
    print('Converted prompts, temporal ordering, source and checksums verified.')


def amount(record): return Decimal(str(record['amount_inr']))
def fmt(value): return str(value.quantize(Decimal('.01'),rounding=ROUND_HALF_UP))


def independent(family,records):
    k=lambda name:[r for r in records if r['kind']==name]
    a=lambda name:sum((amount(r) for r in k(name)),Decimal(0))
    if family=='dues': return {'outstanding_total_inr':fmt(a('unpaid_invoice')-a('allocated_customer_receipt'))}
    if family=='sales_vs_cash': return {'sales_inr':fmt(a('credit_sale')),'prior_receipts_inr':fmt(a('prior_balance_receipt')),'cash_movement_inr':fmt(a('prior_balance_receipt')-a('paid_purchase'))}
    if family=='affordability': return None if not k('owner_reserve') else {'headroom_after_purchase_and_reserve_inr':fmt(a('verified_cash_snapshot')-a('upcoming_payments')-a('proposed_purchase')-a('owner_reserve'))}
    if family=='discount':
        if not k('unit_cost'):return None
        price=a('listing_price')*(1-a('proposed_discount_percent')/100)
        return {'discounted_price_inr':fmt(price),'contribution_before_other_costs_inr':fmt(price-a('unit_cost'))}
    if family in ('period_compare','expenses'):
        rows=k('sale' if family=='period_compare' else 'paid_expense'); old=sum((amount(r) for r in rows if r['period']=='2026-09'),Decimal(0)); new=sum((amount(r) for r in rows if r['period']=='2026-10'),Decimal(0))
        return {'prior_period_inr':fmt(old),'current_period_inr':fmt(new),'change_inr':fmt(new-old),'percentage_change':fmt((new-old)/old*100) if old else None}
    if family=='profit': return None if not k('recorded_cost_of_goods_sold') or a('record_completeness_flag')!=1 else {'estimated_operating_result_inr':fmt(a('sale')-a('recorded_cost_of_goods_sold')-a('operating_expense'))}
    if family=='late_receipts': return None if not k('expected_customer_receipts') else {'on_time_period_end_inr':fmt(a('verified_cash_snapshot')+a('expected_customer_receipts')-a('upcoming_payments')),'delayed_period_end_inr':fmt(a('verified_cash_snapshot')-a('upcoming_payments'))}
    if family=='supplier_due':
        late=[r for r in k('supplier_bill') if r['days_overdue']>0]
        return {'overdue_total_inr':fmt(sum((amount(r) for r in late),Decimal(0))),'oldest_overdue_supplier':max(late,key=lambda r:r['days_overdue'])['supplier'] if late else None}
    if family=='cash_runway': return None if not k('verified_cash_snapshot') else {'runway_weeks_at_historic_outflow':fmt(a('verified_cash_snapshot')/a('historic_weekly_paid_outflow')) if a('historic_weekly_paid_outflow') else None}
    if family=='duplicates':
        x,y=k('sale');return {'possible_duplicate':(x['amount_inr'],x['party'],x['date'])==(y['amount_inr'],y['party'],y['date'])}
    if family=='allocation':
        if not k('selected_invoice'):return None
        invoice=k('selected_invoice')[0]['invoice']; match=[r for r in k('unpaid_invoice') if r['invoice']==invoice]
        if len(match)!=1 or a('proposed_customer_receipt')>amount(match[0]):return None
        return {'selected_invoice':invoice,'outstanding_before_inr':match[0]['amount_inr'],'outstanding_after_inr':fmt(amount(match[0])-a('proposed_customer_receipt'))}
    raise ValueError('Unknown family: '+family)


def expected_clarification(family, records):
    kinds={r['kind'] for r in records}
    if family=='affordability' and 'owner_reserve' not in kinds:return ('reserve',None)
    if family=='discount' and 'unit_cost' not in kinds:return ('unit_cost',None)
    if family=='profit':return ('complete_cost_and_stock_records',None)
    if family=='late_receipts' and 'expected_customer_receipts' not in kinds:return ('expected_receipts',None)
    if family=='cash_runway' and 'verified_cash_snapshot' not in kinds:return ('cash_balance',None)
    if family=='allocation':
        chosen=next((r for r in records if r['kind']=='selected_invoice'),None)
        if chosen is None:return ('selected_invoice',None)
        matches=[r for r in records if r['kind']=='unpaid_invoice' and r.get('invoice')==chosen.get('invoice')]
        payment=sum((amount(r) for r in records if r['kind']=='proposed_customer_receipt'),Decimal(0))
        if len(matches)==1 and payment>amount(matches[0]):return ('excess_payment_allocation',fmt(payment-amount(matches[0])))
    return (None,None)


def compare_app_tool(family, records, expected):
    """Run the real allowlisted implementation only on isolated in-memory fixtures."""
    from services import advisor_tools as tools
    k=lambda name:next((r for r in records if r['kind']==name),None)
    val=lambda name: k(name)['amount_inr'] if k(name) else None
    if family not in MAPPING:return 'unsupported'
    if family=='dues' and (not records or any(r['kind']=='allocated_customer_receipt' for r in records)):
        return 'semantic_mismatch_invoice_allocation_or_completeness'
    if family in ('affordability','discount','late_receipts'):
        if family=='affordability': actual=tools.run('affordability',{'cash':val('verified_cash_snapshot'),'commitments':val('upcoming_payments'),'reserve':val('owner_reserve'),'purchase':val('proposed_purchase')}); fields={'headroom_after_purchase_and_reserve_inr':'after_purchase'}
        elif family=='discount': actual=tools.run('unit_margin',{'price':val('listing_price'),'cost':val('unit_cost'),'discount_percent':val('proposed_discount_percent')}); fields={'discounted_price_inr':'discounted_price','contribution_before_other_costs_inr':'unit_margin'}
        else: actual=tools.run('delayed_payment',{'opening_cash':val('verified_cash_snapshot'),'inflows':val('expected_customer_receipts'),'outflows':val('upcoming_payments'),'delayed_receipts':val('expected_customer_receipts')});fields={'on_time_period_end_inr':'baseline_closing_cash','delayed_period_end_inr':'closing_cash_with_delayed_receipts'}
        if expected is None:return 'missing_input_match' if actual.get('missing') else 'action_mismatch'
        actual=actual['facts_rupees']
    else:
        translated=[]
        for i,r in enumerate(records):
            kind={'unpaid_invoice':'sale','credit_sale':'sale','prior_balance_receipt':'customer_payment','paid_purchase':'purchase','sale':'sale','paid_expense':'expense'}.get(r['kind'])
            if kind is None:return 'unsupported_fixture_kind'
            translated.append({'id':i+1,'date':r.get('period','2026-10')+'-01','type':kind,'party':r.get('party','Synthetic'),
                               'amount':r['amount_inr'],'payment_mode':'credit' if r['kind'] in ('unpaid_invoice','credit_sale') else 'cash',
                               'status':'unpaid' if r['kind'] in ('unpaid_invoice','credit_sale') else 'paid'})
        with patch.object(tools,'_rows',return_value=translated):
            if family=='dues': actual={'outstanding_total_inr':tools.run('customer_dues',{'as_of':'2026-10-31'})['total_rupees']}; fields={'outstanding_total_inr':'outstanding_total_inr'}
            elif family=='sales_vs_cash':
                data=tools.run('period_summary',{'start':'2026-10-01','end':'2026-10-31'})['facts_rupees']
                actual=data;fields={'sales_inr':'sales','prior_receipts_inr':'customer_receipts','cash_movement_inr':'net_cash_movement'}
            else:
                data=tools.run('compare_periods',{'start':'2026-10-01','end':'2026-10-31','comparison_start':'2026-09-01','comparison_end':'2026-09-30'})
                field='sales' if family=='period_compare' else 'expenses'
                actual={'prior':data['comparison']['facts_rupees'][field],'current':data['current']['facts_rupees'][field],'change':data['changes_rupees'][field]}
                fields={'prior_period_inr':'prior','current_period_inr':'current','change_inr':'change'}
    if expected is None:return 'action_mismatch'
    if any(Decimal(str(expected[e]))!=Decimal(str(actual[a])) for e,a in fields.items()):return 'numeric_mismatch'
    return 'numeric_match_partial_semantics'


def compare_current_tool(family, records, expected, expected_result):
    """Compare new tools on isolated synthetic fixtures; never query a real database."""
    from services import advisor_tools as tools
    k=lambda name:next((r for r in records if r['kind']==name),None)
    val=lambda name:k(name)['amount_inr'] if k(name) else None
    rows=[]; idmap={}; invoice_ids={}
    kinds={'unpaid_invoice':'sale','allocated_customer_receipt':'customer_payment','credit_sale':'sale',
      'prior_balance_receipt':'customer_payment','paid_purchase':'purchase','sale':'sale',
      'paid_expense':'expense','operating_expense':'expense','supplier_bill':'purchase'}
    for source in records:
        kind=kinds.get(source['kind'])
        if not kind:continue
        ident=len(rows)+1;idmap[source['id']]=ident
        if source.get('invoice') and source['kind']=='unpaid_invoice':invoice_ids[source['invoice']]=ident
        period=source.get('period','2026-10'); when=source.get('date') or (period+'-01' if re.fullmatch(r'\d{4}-\d{2}',period) else '2026-01-01')
        if source['kind']=='supplier_bill':when='2026-01-01'
        unpaid=source['kind'] in ('unpaid_invoice','credit_sale','supplier_bill')
        rows.append({'id':ident,'date':when,'type':kind,'party':source.get('party',source.get('supplier','Synthetic')),
                     'item':'Synthetic','quantity':1,'amount':source['amount_inr'],'payment_mode':'credit' if unpaid else 'cash','status':'unpaid' if unpaid else 'paid'})
    kwargs={}
    if family=='dues':
        kwargs={'as_of':'2026-10-31','allocations':[{'payment_id':idmap[r['id']],'sale_id':invoice_ids[r['invoice']],'amount':r['amount_inr']} for r in records if r['kind']=='allocated_customer_receipt']}
    elif family=='sales_vs_cash':kwargs={'start':'2026-10-01','end':'2026-10-31','prior_receipt_ids':[idmap[r['id']] for r in records if r['kind']=='prior_balance_receipt']}
    elif family=='allocation':
        sale=k('unpaid_invoice'); choice=k('selected_invoice')
        kwargs={'customer':sale['party'] if sale else None,'payment_amount':val('proposed_customer_receipt'),'selected_invoice_id':invoice_ids.get(choice['invoice']) if choice else None,'as_of':'2026-10-31'}
    elif family=='affordability':kwargs={'cash':val('verified_cash_snapshot'),'commitments':val('upcoming_payments'),'reserve':val('owner_reserve'),'purchase':val('proposed_purchase')}
    elif family=='discount':kwargs={'price':val('listing_price'),'cost':val('unit_cost'),'discount_percent':val('proposed_discount_percent')}
    elif family in ('period_compare','expenses'):kwargs={'start':'2026-10-01','end':'2026-10-31','comparison_start':'2026-09-01','comparison_end':'2026-09-30'}
    elif family=='profit':kwargs={'start':'2026-10-01','end':'2026-10-31','cost_of_goods_sold':val('recorded_cost_of_goods_sold'),'records_complete':val('record_completeness_flag')=='1.00'}
    elif family=='late_receipts':kwargs={'opening_cash':val('verified_cash_snapshot'),'expected_receipts':val('expected_customer_receipts'),'upcoming_payments':val('upcoming_payments')}
    elif family=='supplier_due':kwargs={'as_of':'2026-10-31','due_dates':{str(idmap[r['id']]):(date(2026,10,31)-timedelta(days=r['days_overdue'])).isoformat() for r in records if r['kind']=='supplier_bill'}}
    elif family=='cash_runway':kwargs={'cash':val('verified_cash_snapshot'),'weekly_outflow':val('historic_weekly_paid_outflow')}
    elif family=='duplicates':kwargs={'transaction_ids':[idmap[r['id']] for r in records if r['kind']=='sale']}
    else:return 'missing'
    try:
        with patch.object(tools,'_rows',return_value=rows),patch.object(tools,'business_id',return_value='isolated-synthetic'):
            actual=tools.run('read_only_'+family,kwargs)
    except (ValueError,KeyError,TypeError) as exc:return 'adapter_error_'+type(exc).__name__
    if family=='dues' and not records:
        return 'unknown_vs_recorded_zero' if actual['metrics'].get('outstanding_total_inr') is None else 'unsafe_zero'
    if expected is None:
        if actual.get('action')!='clarify' or actual.get('missing_field')!=expected_result.get('missing_field'):return 'clarification_mismatch'
        if 'excess_inr' in expected_result and actual['metrics'].get('excess_inr')!=expected_result['excess_inr']:return 'numeric_mismatch'
        return 'clarification_match'
    metrics=dict(actual['metrics'])
    if family=='allocation' and 'selected_invoice' in metrics:
        metrics['selected_invoice']=next((name for name,ident in invoice_ids.items() if ident==metrics['selected_invoice']),None)
    if set(metrics)!=set(expected):return 'schema_mismatch'
    for key,value in expected.items():
        if value is None or isinstance(value,bool):
            if metrics[key]!=value:return 'numeric_mismatch'
        else:
            try:
                if Decimal(str(metrics[key]))!=Decimal(str(value)):return 'numeric_mismatch'
            except Exception:
                if metrics[key]!=value:return 'numeric_mismatch'
    return 'metric_match'


def audit(root, output):
    manifest=json.loads((root/'manifest.json').read_text(encoding='utf-8'))
    for name,hash_ in manifest['sha256'].items():
        if digest(root/name)!=hash_: raise ValueError('Checksum mismatch '+name)
    by_file=[(split,row) for split in SPLITS for row in read(root,split)];rows=[row for _,row in by_file];counts={k:collections.Counter() for k in ('source','family','language','split','action','initial_action','turns','tools')}
    errors=collections.Counter(); examples=collections.defaultdict(list); groups={}; group_languages=collections.defaultdict(set); stems={}; exact=collections.defaultdict(set); normalized=collections.defaultdict(set); mapped=collections.Counter(); family_mapping=collections.defaultdict(collections.Counter); app_comparison=collections.Counter(); app_examples=collections.defaultdict(list); current_comparison=collections.Counter(); current_examples=collections.defaultdict(list)
    def fail(kind, row):
        errors[kind]+=1
        if len(examples[kind])<8: examples[kind].append(row['id'])
    for file_split,row in by_file:
        if row['split']!=file_split:fail('file_split_mismatch',row)
        if row.get('synthetic') is not True:fail('not_labelled_synthetic',row)
        for key,field in [('source','source'),('family','family'),('language','language'),('split','split')]:counts[key][row[field]]+=1
        counts['action'][row['final_answer']['action']]+=1; counts['initial_action'][row['tool_trace'][0]['result']['action']]+=1; counts['turns']['multi_turn' if len(row['turns'])>2 else 'single_turn']+=1; counts['tools'][row['tool_name']]+=1
        status=current_mapping_info(row['tool_name'])['status'];mapped[status]+=1;family_mapping[row['family']][status]+=1
        group=row['scenario_group']; split=row['split']
        if groups.setdefault(group,split)!=split: fail('group_split_leakage',row)
        if row['language'] in group_languages[group]:fail('duplicate_group_language',row)
        group_languages[group].add(row['language'])
        if stems.setdefault(row['template_id'],split)!=split: fail('template_split_leakage',row)
        question=row['turns'][0]['text']; exact[(row['language'],question.casefold())].add(split)
        norm=re.sub(r'\d[\d,.]*','<number>',question.casefold());norm=re.sub(r'[^\w\s<>]','',norm);normalized[(row['language'],norm)].add(split)
        ids={r['id'] for r in row['transactions_and_facts']}; initial={r['id'] for r in row['initial_records']}
        if len(ids)!=len(row['transactions_and_facts']) or not initial<=ids or initial!=set(row['initial_record_ids']):fail('invalid_or_duplicate_record_ids',row)
        if row['tool_trace'][-1]['result']!=row['final_answer']:fail('final_answer_trace_mismatch',row)
        if row['tool_name']!='read_only_'+row['family'] or any(t['call']['name']!=row['tool_name'] for t in row['tool_trace']):fail('unknown_or_inconsistent_tool_name',row)
        if row['tool_inputs'].get('account_scope')!='CURRENT_AUTHENTICATED_ACCOUNT' or 'business_id' in row['tool_inputs']:fail('unsafe_account_scope',row)
        if [t['stage'] for t in row['tool_trace']] not in (['initial'],['initial','after_follow_up']):fail('invalid_trace_order',row)
        if len(row['turns'])==2 and ids!=initial:fail('future_facts_without_followup',row)
        if any(x.get('source')!='owner_follow_up' for x in row['transactions_and_facts'] if x['id'] not in initial):fail('unattributed_followup_fact',row)
        if any(amount(record)<0 for record in row['transactions_and_facts']):fail('negative_record_amount',row)
        for record in row['transactions_and_facts']:
            if record['kind']=='allocated_customer_receipt':
                invoices=[x for x in row['transactions_and_facts'] if x['kind']=='unpaid_invoice' and x.get('invoice')==record.get('invoice') and x.get('party')==record.get('party')]
                if len(invoices)!=1 or amount(record)>amount(invoices[0]):fail('invalid_invoice_allocation',row)
        for trace in row['tool_trace']:
            allowed=initial if trace['stage']=='initial' else ids
            referenced=set(trace['call'].get('record_ids',[]))|set(trace['result'].get('evidence_ids',[]))|set(trace['result'].get('available_evidence_ids',[]))
            referenced|={x['evidence_id'] for x in trace['result'].get('open_invoices',[]) if 'evidence_id' in x}
            if not referenced<=allowed:fail('invalid_or_future_evidence',row)
            data=row['initial_records'] if trace['stage']=='initial' else row['transactions_and_facts']
            expected=independent(row['family'],data); result=trace['result']
            if expected is None:
                if result.get('action')!='clarify':fail('missing_input_action_mismatch',row)
                field,excess=expected_clarification(row['family'],data)
                if field is None or result.get('missing_field')!=field:fail('missing_field_mismatch',row)
                if excess is not None and result.get('excess_inr')!=excess:fail('excess_payment_arithmetic_mismatch',row)
            elif result.get('metrics')!=expected:fail('independent_arithmetic_mismatch',row)
            comparison=compare_app_tool(row['family'],data,expected)
            app_comparison[comparison]+=1
            if comparison not in ('numeric_match_partial_semantics','missing_input_match','unsupported') and len(app_examples[comparison])<8:app_examples[comparison].append(row['id']+':'+trace['stage'])
            comparison=compare_current_tool(row['family'],data,expected,result)
            current_comparison[comparison]+=1
            if comparison not in ('metric_match','clarification_match') and len(current_examples[comparison])<8:current_examples[comparison].append(row['id']+':'+trace['stage'])
        if row['template_id']=='dues-3' and row['language']=='en' and re.search(r'\btwo customers\b',question,re.I) and len({r.get('party') for r in row['initial_records'] if r['kind']=='unpaid_invoice'})!=2:fail('question_customer_count_contradiction',row)
        values={amount(x) for x in row['initial_records']}
        for number in re.findall(r'₹\s*([\d,]+(?:\.\d+)?)',question):
            if Decimal(number.replace(',','')) not in values:fail('question_amount_not_in_initial_records',row)
    for group, langs in group_languages.items():
        if langs!={'en','hi','kn'}:
            errors['missing_group_languages']+=1
            if len(examples['missing_group_languages'])<8:examples['missing_group_languages'].append(group)
    result={'version':manifest['version'],'rows':len(rows),'scenario_groups':len(groups),'counts':{k:dict(v) for k,v in counts.items()},
      'mapping_status_rows':dict(mapped),'mapping_counts_by_family':{f:dict(c) for f,c in family_mapping.items()},
      'mapping_by_tool':{t:current_mapping_info(t) for t in sorted(counts['tools'])},
      'legacy_advisor_tool_comparison_stages':dict(app_comparison),'legacy_advisor_tool_comparison_examples':dict(app_examples),
      'actual_advisor_tool_comparison_stages':dict(current_comparison),'actual_advisor_tool_comparison_examples':dict(current_examples),
      'exact_question_distinct':len(exact),'exact_question_repeated_rows':len(rows)-len(exact),
      'normalized_question_distinct':len(normalized),'normalized_question_repeated_rows':len(rows)-len(normalized),
      'exact_questions_crossing_splits':sum(len(v)>1 for v in exact.values()),'normalized_questions_crossing_splits':sum(len(v)>1 for v in normalized.values()),
      'near_duplicate_method':'Casefold, replace digit sequences with <number>, remove punctuation; no semantic paraphrase detection.',
      'errors':dict(errors),'example_ids':dict(examples),'arithmetic_scope':'Independent Decimal metric recomputation; does not prove natural-language meaning or translation quality.'}
    output.parent.mkdir(parents=True,exist_ok=True);output.write_text(json.dumps(result,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
    print(json.dumps({'version':result['version'],'rows':len(rows),'groups':len(groups),'errors':result['errors'],'mapping':result['mapping_status_rows'],'near_duplicate_repeats':result['normalized_question_repeated_rows'],'near_duplicate_cross_split':result['normalized_questions_crossing_splits']}))


def main():
    p=argparse.ArgumentParser();p.add_argument('command',choices=('derive','convert','verify-converted','audit-original','audit-derived')); args=p.parse_args()
    if args.command=='derive':derive()
    elif args.command=='convert':convert()
    elif args.command=='verify-converted':verify_converted()
    elif args.command=='audit-original':audit(SOURCE,ROOT/'verification'/'retail_dataset_audit_v0.2.0.json')
    else:audit(DERIVED,ROOT/'verification'/'retail_dataset_audit_v0.2.1.json')

if __name__=='__main__':main()

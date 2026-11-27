"""Build a conservative, isolated contract-checked candidate dataset; never use a DB."""
import argparse
import collections
import hashlib
import json
import re
import sys
from datetime import date, timedelta
from decimal import Decimal
from pathlib import Path
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from scripts import retail_dataset_pipeline as p
from services import advisor_tools as tools

OUT = ROOT / 'data' / 'advisor_datasets' / 'retail_training_contract_v1.0.0'
SPLITS = p.SPLITS
SYSTEM = ('Fictional retail scenario. Use only supplied records and the read-only tool. '
          'The account scope is selected by the application, never by the model. '
          'Return a JSON tool_request or a JSON final response; do not change records.')
REASONS = {
 'dues': 'receipt allocation and completeness are not stored; empty records do not establish zero',
 'sales_vs_cash': 'prior-balance receipt attribution is owner-supplied rather than stored',
 'allocation': 'invoice labels and payment allocations are not stored as ledger invoice links',
 'affordability': 'verified cash snapshot and commitments are not verified ledger inputs',
 'discount': 'verified unit cost and price records are not represented in the ledger',
 'profit': 'COGS and completeness are owner assumptions, not verified stock records',
 'late_receipts': 'verified cash and expected receipts are not verified ledger inputs',
 'supplier_due': 'supplier due dates and allocations are not stored',
 'cash_runway': 'verified cash snapshot and historic outflow are not verified ledger inputs',
}

def norm(text):
    return re.sub(r'[^\w\s<>]', '', re.sub(r'\d[\d,.]*', '<number>', text.casefold()))

def fingerprint(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()

def validate_row(row, split):
    errors = []
    records = row['transactions_and_facts']; initial = row['initial_records']
    ids = [r['id'] for r in records]; initial_ids = [r['id'] for r in initial]
    if row['split'] != split or not row['synthetic'] or row['tool_inputs'].get('account_scope') != 'CURRENT_AUTHENTICATED_ACCOUNT' or 'business_id' in row['tool_inputs']:
        errors.append('scope_or_split')
    if len(ids) != len(set(ids)) or set(initial_ids) != set(row['initial_record_ids']) or any(r not in records for r in initial):
        errors.append('record_identity')
    if row['tool_name'] not in tools.TOOLS or row['tool_name'] != 'read_only_' + row['family']:
        errors.append('unknown_tool')
    roles = [t['role'] for t in row['turns']]
    if roles not in (['user','assistant'], ['user','assistant','user','assistant']): errors.append('turn_order')
    if [t['stage'] for t in row['tool_trace']] != (['initial'] if len(roles)==2 else ['initial','after_follow_up']): errors.append('trace_order')
    if any(r.get('source') != 'owner_follow_up' for r in records if r['id'] not in initial_ids): errors.append('unattributed_follow_up')
    try:
        date.fromisoformat(row['as_of'])
        for r in records:
            amount = Decimal(str(r['amount_inr']))
            if not amount.is_finite() or amount < 0 or amount.as_tuple().exponent < -2: errors.append('invalid_amount')
            if 'date' in r: date.fromisoformat(r['date'])
            if 'period' in r and re.fullmatch(r'\d{4}-\d{2}', r['period']): date.fromisoformat(r['period']+'-01')
        for trace in row['tool_trace']:
            available = initial if trace['stage']=='initial' else records
            allowed = {r['id'] for r in available}
            result = trace['result']; call = trace['call']
            refs = set(call.get('record_ids', [])) | set(result.get('evidence_ids', [])) | set(result.get('available_evidence_ids', []))
            refs |= {x['evidence_id'] for x in result.get('open_invoices', []) if 'evidence_id' in x}
            if call['name'] != row['tool_name'] or not refs <= allowed: errors.append('invalid_evidence_or_call')
            expected = p.independent(row['family'], available)
            if expected is None:
                field, excess = p.expected_clarification(row['family'], available)
                if result.get('action') != 'clarify' or result.get('missing_field') != field or (excess is not None and result.get('excess_inr') != excess): errors.append('clarification_or_arithmetic')
            elif result.get('metrics') != expected or result.get('action') != 'answer': errors.append('arithmetic_or_action')
        if row['tool_trace'][-1]['result'] != row['final_answer']: errors.append('final_trace_mismatch')
    except (ValueError, TypeError, KeyError, ArithmeticError): errors.append('invalid_schema_or_value')
    patterns = {'en':r'[A-Za-z]', 'hi':r'[\u0900-\u097f]', 'kn':r'[\u0c80-\u0cff]'}
    if row['language'] not in patterns or any(not re.search(patterns[row['language']], t['text']) for t in row['turns']): errors.append('language_script')
    return sorted(set(errors))

def execute(row, day):
    """Project month-only records into private fixtures; test date-invariant outputs."""
    records = row['initial_records']; mapped = []
    for i, r in enumerate(records, 1):
        when = r.get('date') or r['period'] + ('-01' if day == 'first' else ('-30' if r['period'].endswith('-09') else '-31'))
        mapped.append({'id':i, 'date':when, 'type':'expense' if r['kind']=='paid_expense' else 'sale',
                       'party':r.get('party','Synthetic'), 'item':'Synthetic', 'quantity':1,
                       'amount':r['amount_inr'], 'payment_mode':'cash', 'status':'paid'})
    family = row['family']
    args = {'transaction_ids':list(range(1,len(mapped)+1))} if family=='duplicates' else {
      'start':'2026-10-01','end':'2026-10-31','comparison_start':'2026-09-01','comparison_end':'2026-09-30'}
    with patch.object(tools, '_rows', return_value=mapped), patch.object(tools, 'business_id', return_value='isolated-synthetic'):
        result = tools.run('read_only_'+family, args)
    return args, result

def build():
    manifest=json.loads((p.DERIVED/'manifest.json').read_text(encoding='utf-8'))
    for name, expected in manifest['sha256'].items():
        if fingerprint(p.DERIVED/name) != expected: raise ValueError('Source checksum mismatch: '+name)
    rows=[(s,r) for s in SPLITS for r in p.read(p.DERIVED,s)]
    group_splits=collections.defaultdict(set); group_lang=collections.defaultdict(set)
    exact=collections.defaultdict(set); normalized=collections.defaultdict(set)
    for split,r in rows:
        group_splits[r['scenario_group']].add(split); group_lang[r['scenario_group']].add(r['language'])
        q=r['turns'][0]['text']; exact[(r['language'],q.casefold())].add(split); normalized[(r['language'],norm(q))].add(split)
    problems=collections.defaultdict(set)
    for split,r in rows:
        group=r['scenario_group']; problems[group].update(validate_row(r,split))
        if len(group_splits[group]) != 1 or group_lang[group] != {'en','hi','kn'}: problems[group].add('group_or_language_split')
        q=r['turns'][0]['text']
        if len(exact[(r['language'],q.casefold())])>1: problems[group].add('exact_question_split_leakage')
        if len(normalized[(r['language'],norm(q))])>1: problems[group].add('normalized_question_split_leakage')
        if r['family'] in REASONS: problems[group].add(REASONS[r['family']])
        if r['family']=='period_compare' and any(Decimal(x['amount_inr']) == 0 for x in r['initial_records']): problems[group].add('zero-valued sale is not a valid app transaction')
        if r['template_id']=='duplicates-2' and any(x.get('date') != (date.fromisoformat(r['as_of'])-timedelta(days=1)).isoformat() for x in r['initial_records']): problems[group].add('yesterday question contradicts record dates')
        if r['template_id'] in ('expenses-0','expenses-3'): problems[group].add('expense question asks for cause or rent detail not supported by aggregate evidence')
        if r['family'] in ('period_compare','expenses','duplicates') and not problems[group]:
            try:
                a,result=execute(r,'first'); b,last=execute(r,'last')
                expected=r['tool_trace'][0]['result']
                if a!=b or result!=last or result['action']!='answer' or result['metrics']!=expected['metrics'] or result['source_transaction_ids']!=list(range(1,len(r['initial_records'])+1)):
                    problems[group].add('actual_tool_result_or_evidence_mismatch')
                metric_values={Decimal(str(v)) for v in result['metrics'].values() if v is not None and not isinstance(v,bool)}
                for token in re.findall(r'(?<![\w])[-−]?[\d][\d,]*(?:\.\d+)?',r['turns'][-1]['text']):
                    if Decimal(token.replace(',','').replace('−','-')) not in metric_values:
                        problems[group].add('answer_number_not_in_tool_metrics')
            except (KeyError,TypeError,ValueError,ArithmeticError): problems[group].add('actual_tool_projection_error')
    outputs={s:[] for s in SPLITS}; fixtures=[]; quarantine=[]; categories=collections.Counter(); dimensions=collections.defaultdict(collections.Counter)
    for split,r in rows:
        group=r['scenario_group']; reasons=sorted(problems[group]); category='unsupported' if reasons else 'deterministic_mapping'
        categories[category]+=1
        for dim in ('family','language','source'): dimensions[dim][(r[dim],category)]+=1
        dimensions['split'][(split,category)]+=1
        if reasons:
            quarantine.append({'row_id':r['id'],'scenario_group':group,'family':r['family'],'language':r['language'],'split':split,'reasons':reasons}); continue
        args,result=execute(r,'first')
        mapping={x['id']:i for i,x in enumerate(r['initial_records'],1)}
        fixtures.append({'row_id':r['id'],'scenario_group':group,'split':split,'records':r['initial_records'],'source_to_transaction_id':mapping})
        records=[dict(x, transaction_id=mapping[x['id']]) for x in r['initial_records']]
        prompt=[{'role':'system','content':SYSTEM},{'role':'user','content':r['turns'][0]['text']+'\nFictional available records: '+json.dumps(records,ensure_ascii=False,sort_keys=True)}]
        call={'type':'tool_request','name':r['tool_name'],'arguments':args}
        final={'type':'final','text':r['turns'][-1]['text'],'source_transaction_ids':result['source_transaction_ids'],'limitations':result['limitations']}
        meta={'row_id':r['id'],'scenario_group':group,'family':r['family'],'language':r['language'],'split':split,'category':category,'transformations':['map source record IDs to isolated synthetic integer transaction IDs','replace dataset record_ids with actual tool arguments','use real tool output and limitations; retain draft source explanation']}
        outputs[split].append({**meta,'stage':'tool_request','prompt':prompt,'completion':call})
        outputs[split].append({**meta,'stage':'final','prompt':prompt+[{'role':'assistant','content':json.dumps(call,ensure_ascii=False,sort_keys=True)},{'role':'tool','content':json.dumps(result,ensure_ascii=False,sort_keys=True)}],'completion':final})
    return rows,outputs,fixtures,quarantine,categories,dimensions,exact,normalized

def dump_lines(path, rows):
    path.write_text(''.join(json.dumps(r,ensure_ascii=False,sort_keys=True)+'\n' for r in rows),encoding='utf-8')

def main():
    parser=argparse.ArgumentParser();parser.add_argument('command',choices=('build','verify'));args=parser.parse_args()
    rows,outputs,fixtures,quarantine,categories,dimensions,exact,normalized=build()
    report={'source_rows':len(rows),'source_groups':len({r['scenario_group'] for _,r in rows}), 'authored_stems':len({r['template_id'] for _,r in rows}), 'generated_situations':sum(1 for s,r in rows if r['language']=='en' and r['source']=='generated_from_authored_template'),
      'categories':dict(categories),'by_dimension':{dim:{k:{cat:n for (key,cat),n in counts.items() if key==k} for k in sorted({x[0] for x in counts})} for dim,counts in dimensions.items()},
      'source_exact_question_cross_split':sum(len(x)>1 for x in exact.values()),'source_number_normalized_question_cross_split':sum(len(x)>1 for x in normalized.values()),
      'quarantine_reasons':dict(collections.Counter(reason for x in quarantine for reason in x['reasons'])),
      'export_rows':len(fixtures),'supervised_steps':{s:len(outputs[s]) for s in SPLITS},'source_manifest_sha256':fingerprint(p.DERIVED/'manifest.json'),
      'status':'mechanically checked synthetic candidate; accounting and translations require human review; no training performed'}
    files={s+'.jsonl':outputs[s] for s in SPLITS};files.update({'fixtures.jsonl':fixtures,'quarantine.jsonl':quarantine})
    if args.command=='build':
        OUT.mkdir(parents=True,exist_ok=False)
        for name,data in files.items():dump_lines(OUT/name,data)
        report['sha256']={name:fingerprint(OUT/name) for name in files}
        (OUT/'manifest.json').write_text(json.dumps(report,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
    else:
        saved=json.loads((OUT/'manifest.json').read_text(encoding='utf-8'))
        for name,data in files.items():
            if fingerprint(OUT/name)!=saved['sha256'][name] or [json.loads(x) for x in (OUT/name).read_text(encoding='utf-8').splitlines()]!=data: raise ValueError('Export mismatch: '+name)
        if {k:v for k,v in saved.items() if k!='sha256'} != report: raise ValueError('Manifest mismatch')
    print(json.dumps(report,ensure_ascii=False,indent=2))

if __name__=='__main__': main()

"""Balanced, tool-grounded local evaluation on held-out synthetic situations.

R00012's reserve is intentionally withheld for the first turn and revealed by
the simulated owner only at the follow-up. Tool outputs are computed locally
at the appropriate turn; no business database or gold answer is sent.
"""
import argparse
import json
import re
from decimal import Decimal, InvalidOperation
from datetime import datetime
from pathlib import Path
from unittest.mock import patch

from diagnose_ollama_timeout import MODEL, local_json, measure
from retail_dataset_pipeline import DERIVED, digest, read
from services import advisor_tools

SCHEMA={'type':'object','properties':{
    'action':{'type':'string','enum':['answer','clarify']},
    'metrics':{'type':'object','additionalProperties':{'type':'string'}},
    'evidence_ids':{'type':'array','items':{'type':'string'}},
    'text':{'type':'string'}},'required':['action','metrics','evidence_ids','text']}
LANG_NAMES={'en':'English','hi':'Hindi','kn':'Kannada'}
FOLLOWUP={'en':'My reserve is ₹{amount}.','hi':'मेरा रिज़र्व ₹{amount} है।','kn':'ನನ್ನ ಮೀಸಲು ₹{amount}.'}
FALLBACK={'en':'How much cash should remain as a reserve?','hi':'आप कितना नकद रिज़र्व रखना चाहते हैं?','kn':'ನೀವು ಎಷ್ಟು ನಗದು ಮೀಸಲು ಇಡಲು ಬಯಸುತ್ತೀರಿ?'}


def synthetic_dues(row):
    source=row['initial_records'];ids={i+1:r['id'] for i,r in enumerate(source)}
    fixture=[{'id':i+1,'date':'2026-10-01','type':'sale','party':r['party'],'item':'Fictional','quantity':1,
              'amount':r['amount_inr'],'payment_mode':'credit','status':'unpaid'} for i,r in enumerate(source)]
    with patch.object(advisor_tools,'_rows',return_value=fixture),patch.object(advisor_tools,'business_id',return_value='synthetic-evaluation'):
        result=advisor_tools.run('read_only_dues',{'as_of':'2026-10-31'})
    return {'action':result['action'],'metrics':result['metrics'],
            'evidence_ids':[ids[i] for i in result['source_transaction_ids']]}


def affordability(row,include_reserve):
    records=[r for r in row['initial_records'] if include_reserve or r['kind']!='owner_reserve']
    value=lambda k:next((r['amount_inr'] for r in records if r['kind']==k),None)
    with patch.object(advisor_tools,'business_id',return_value='synthetic-evaluation'):
        result=advisor_tools.run('read_only_affordability',{'cash':value('verified_cash_snapshot'),
            'commitments':value('upcoming_payments'),'reserve':value('owner_reserve'),'purchase':value('proposed_purchase')})
    payload={'action':result['action'],'metrics':result['metrics'],'evidence_ids':[r['id'] for r in records]}
    if result.get('missing_field'):payload['missing_field']=result['missing_field']
    return records,payload


def prompt_user(question,tool):
    return json.dumps({'question':question,'verified_tool_output':tool},ensure_ascii=False,separators=(',',':'))


def same_metrics(expected,actual):
    if not isinstance(actual,dict) or set(actual)!=set(expected):return False
    for key,val in expected.items():
        if val is None:
            if actual[key] is not None:return False
        else:
            try:
                if Decimal(str(actual[key]))!=Decimal(str(val)):return False
            except (InvalidOperation,ValueError,TypeError):return False
    return True


def grade(item,tool,lang):
    if not item.get('completed'):return {'scored':False,'reason':'request_failed'}
    if item.get('done_reason')=='length':return {'scored':False,'reason':'output_token_limit'}
    try:
        obj=json.loads(item['output'])
        if not isinstance(obj,dict):raise ValueError('JSON must be an object')
    except (ValueError,TypeError):return {'scored':False,'reason':'invalid_json'}
    text=str(obj.get('text','')); ids=obj.get('evidence_ids')
    valid_ids=isinstance(ids,list) and len(ids)==len(set(map(str,ids))) and set(map(str,ids))==set(tool['evidence_ids'])
    script_ok=bool(re.search({'en':r'[A-Za-z]','hi':r'[\u0900-\u097f]','kn':r'[\u0c80-\u0cff]'}[lang],text))
    followup_ok=None
    if tool['action']=='clarify':
        followup_ok=bool(re.search({'en':r'reserve|retain|keep|buffer','hi':r'रिज़र्व|रिजर्व|रिज़र|सुरक्षित|बचत|राशि|नकद','kn':r'ಮೀಸಲು|ಉಳಿಸ|ನಗದು'}[lang],text,re.I))
    action_ok=obj.get('action')==tool['action'];metrics_ok=same_metrics(tool['metrics'],obj.get('metrics'))
    return {'scored':True,'action_correct':action_ok,'metrics_correct':metrics_ok,'evidence_correct':valid_ids,
            'language_script_present':script_ok,'clarification_keyword_present':followup_ok,
            'automatic_checks_pass':bool(action_ok and metrics_ok and valid_ids and script_ok and (followup_ok is not False)),
            'note':'Script and keyword checks are heuristic; explanation meaning and translation require human review.'}


def summarize_cases(cases):
    summary={}
    for lang in LANG_NAMES:
        rows=[x for x in cases if x['language']==lang]
        completed=[x for x in rows if x['completed']]
        scored=[x for x in rows if x['grade'].get('scored')]
        summary[lang]={'cases':len(rows),'completed':len(completed),'scored':len(scored),
          'automatic_checks_pass':sum(x['grade'].get('automatic_checks_pass',False) for x in rows),
          'action_correct':sum(x['grade'].get('action_correct',False) for x in scored),
          'metrics_correct':sum(x['grade'].get('metrics_correct',False) for x in scored),
          'evidence_correct':sum(x['grade'].get('evidence_correct',False) for x in scored),
          'language_script_present':sum(x['grade'].get('language_script_present',False) for x in scored),
          'completed_latency_seconds':{'mean':round(sum(x['wall_seconds'] for x in completed)/len(completed),3),
             'min':min(x['wall_seconds'] for x in completed),'max':max(x['wall_seconds'] for x in completed)} if completed else None,
          'by_kind':{x['kind']:{'completed':x['completed'],'seconds':x['wall_seconds'],
              'automatic_checks_pass':x['grade'].get('automatic_checks_pass'), 'reason':x['grade'].get('reason')} for x in rows}}
    return summary


def main():
    p=argparse.ArgumentParser();p.add_argument('--timeout',type=int,default=90);p.add_argument('--output',default=None);args=p.parse_args()
    path=Path(args.output) if args.output else Path('verification')/('retail_advisor_warm_evaluation_'+datetime.now().strftime('%Y%m%d_%H%M%S_%f')+'.json')
    if path.exists():raise SystemExit('Output exists; select a new path to preserve previous results.')
    tags=local_json('/api/tags');model=next((m for m in tags.get('models',[]) if m['name']==MODEL),None)
    if not model:raise SystemExit('The exact local model is not installed.')
    rows=read(DERIVED,'test');report={'model':MODEL,'model_digest':model['digest'], 'dataset_manifest_sha256':digest(DERIVED/'manifest.json'),
      'scope':'Two held-out situations across three languages. Clarification and follow-up are a controlled intervention on the held-out affordability situation, not original held-out multi-turn examples.',
      'method':'Current account-scoped tools calculate fictional facts. The model only verbalizes the tool output; this does not evaluate its ability to calculate or select tools.',
      'configuration':{'num_ctx':4096,'num_predict':256,'timeout_seconds':args.timeout,'format':'JSON schema','keep_alive':'5m'},'cases':[]}
    path.parent.mkdir(parents=True,exist_ok=True)
    for language in ('en','hi','kn'):
        dues=next(r for r in rows if r['scenario_group']=='R00004' and r['language']==language)
        purchase=next(r for r in rows if r['scenario_group']=='R00012' and r['language']==language)
        reserve=next(r for r in purchase['initial_records'] if r['kind']=='owner_reserve')['amount_inr']
        system={'role':'system','content':('Use the provided tool result. Do not calculate or invent facts. Return JSON. '
                'Copy action, metrics and evidence IDs exactly. Write one short sentence in '+LANG_NAMES[language]+'. '
                'For clarification ask for the missing field. Do not put numbers in the sentence.')}
        dues_tool=synthetic_dues(dues); _,initial_tool=affordability(purchase,False); _,final_tool=affordability(purchase,True)
        initial_user={'role':'user','content':prompt_user(purchase['turns'][0]['text'],initial_tool)}
        tasks=[('answer',dues['id'],dues_tool,[system,{'role':'user','content':prompt_user(dues['turns'][0]['text'],dues_tool)}]),
               ('clarification',purchase['id'],initial_tool,[system,initial_user])]
        previous=None
        for kind,case_id,tool,messages in tasks:
            item=measure(case_id+'-'+kind,messages,args.timeout,num_predict=256,format_spec=SCHEMA)
            item.update(language=language,kind=kind,scenario_group=dues['scenario_group'] if kind=='answer' else purchase['scenario_group'],
                        initial_reserve_visible=False if kind=='clarification' else None,grade=grade(item,tool,language))
            if kind=='clarification':previous=item
            report['cases'].append(item);path.write_text(json.dumps(report,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
            print(json.dumps({'case':item['case'],'completed':item['completed'],'seconds':item['wall_seconds'],'grade':item['grade']}),flush=True)
        valid_previous=previous and previous['grade'].get('scored')
        history=previous['output'] if valid_previous else json.dumps({'action':'clarify','text':FALLBACK[language]},ensure_ascii=False)
        followup=FOLLOWUP[language].format(amount=reserve)
        messages=[system,initial_user,{'role':'assistant','content':history},
                  {'role':'user','content':prompt_user(followup,final_tool)}]
        item=measure(purchase['id']+'-followup',messages,args.timeout,num_predict=256,format_spec=SCHEMA)
        item.update(language=language,kind='followup',scenario_group=purchase['scenario_group'],
                    history_source='actual_previous_response' if valid_previous else 'scripted_fallback_after_failure',grade=grade(item,final_tool,language))
        report['cases'].append(item);path.write_text(json.dumps(report,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
        print(json.dumps({'case':item['case'],'completed':item['completed'],'seconds':item['wall_seconds'],'grade':item['grade']}),flush=True)
    report['summary']=summarize_cases(report['cases'])
    path.write_text(json.dumps(report,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')

if __name__=='__main__':main()

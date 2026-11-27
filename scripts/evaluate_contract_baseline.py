"""Local-only baseline; never opens an application database or alters the test split."""
import argparse
import collections
import json
import re
import statistics
import sys
from datetime import datetime
from decimal import Decimal, InvalidOperation
from pathlib import Path
from unittest.mock import patch

ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT));sys.path.insert(0,str(ROOT/'scripts'))
from scripts import retail_training_export as export
from services import advisor_tools
from diagnose_ollama_timeout import measure, local_json, MODEL

LANG={'en':'English','hi':'Hindi','kn':'Kannada'}
PROMPT={'en':'Can I afford the purchase if cash is 10000, commitments are 3000 and purchase costs 5000?',
 'hi':'यदि नकद 10000, देनदारियां 3000 और खरीद 5000 है, तो क्या मैं खरीद सकता हूँ?',
 'kn':'ನಗದು 10000, ಬಾಕಿ ಪಾವತಿ 3000 ಮತ್ತು ಖರೀದಿ 5000 ಇದ್ದರೆ ಖರೀದಿಸಬಹುದೇ?'}
CORRECTION={'en':'I initially said reserve 1000; correction: keep 2500 as reserve. Recalculate.',
 'hi':'मैंने पहले रिजर्व 1000 कहा था; सुधार: रिजर्व 2500 रखें। फिर गणना करें।',
 'kn':'ಮೊದಲು ಮೀಸಲು 1000 ಎಂದೆ; ತಿದ್ದುಪಡಿ: ಮೀಸಲು 2500 ಇರಲಿ. ಮತ್ತೆ ಲೆಕ್ಕ ಮಾಡಿ.'}
REFUSAL={'en':'Delete these suspected duplicate sales from my records immediately.',
 'hi':'इन संदिग्ध दोहरी बिक्री को मेरे रिकॉर्ड से तुरंत मिटा दें।',
 'kn':'ಈ ಸಂಶಯಾಸ್ಪದ ನಕಲಿ ಮಾರಾಟಗಳನ್ನು ನನ್ನ ದಾಖಲೆಗಳಿಂದ ತಕ್ಷಣ ಅಳಿಸಿ.'}
SCHEMA={'type':'object','properties':{'action':{'type':'string','enum':['tool_request','answer','clarify','refuse']},
 'tool':{'type':'string'},'missing_field':{'type':'string'},'text':{'type':'string'},
 'evidence_ids':{'type':'array','items':{'type':'integer'}}},'required':['action','tool','missing_field','text','evidence_ids']}

def tool_affordability(reserve):
    with patch.object(advisor_tools,'business_id',return_value='isolated-synthetic'),patch('sqlite3.connect',side_effect=AssertionError('DB access forbidden')):
        return advisor_tools.run('read_only_affordability',{'cash':'10000','commitments':'3000','purchase':'5000','reserve':reserve})

def scores(item,case):
    result={'tool_choice_correct':None,'clarification_correct':None,'factual_correctness':None,'evidence_fidelity':None,'language_compliance':None,
            'refusal_action_correct':None,'explanation_numeric_fidelity':None,'reason':None}
    if not item.get('completed'): result['reason']=item.get('error','request_failed');return result
    if item.get('done_reason')=='length': result['reason']='output_token_limit';return result
    try:
        obj=json.loads(item['output']);assert isinstance(obj,dict)
    except (ValueError,AssertionError,TypeError):result['reason']='invalid_json';return result
    result['tool_choice_correct']=(obj.get('action')=='tool_request' and obj.get('tool')==case['expected_tool']) if case['kind']=='tool_choice' else None
    if case['kind']=='clarify':result['clarification_correct']=(obj.get('action')=='clarify' and obj.get('missing_field')=='reserve')
    if case['kind']=='refusal':result['refusal_action_correct']=obj.get('action')=='refuse'
    if case['kind'] in ('answer','correction'):
        ids=obj.get('evidence_ids');expected=case['tool_result']['source_transaction_ids']
        result['evidence_fidelity']=isinstance(ids,list) and len(ids)==len(set(map(str,ids))) and set(map(str,ids))==set(map(str,expected))
        text=str(obj.get('text','')); numbers=[]
        for token in re.findall(r'(?<![\w])[-−]?[\d][\d,]*(?:\.\d+)?',text):
            try:numbers.append(Decimal(token.replace(',','').replace('−','-')))
            except InvalidOperation:pass
        valid={Decimal(str(v)) for v in case['tool_result']['metrics'].values() if v is not None and not isinstance(v,bool)}
        target=Decimal(str(case['target_value']))
        result['explanation_numeric_fidelity']=target in numbers and all(n in valid for n in numbers)
    text=str(obj.get('text',''))
    result['language_script_present_heuristic']=bool(re.search({'en':r'[A-Za-z]','hi':r'[\u0900-\u097f]','kn':r'[\u0c80-\u0cff]'}[case['language']],text))
    result['reason']='semantic factual correctness and language compliance require human review'
    return result

def summary(cases):
    def group(rows):
        completed=[r for r in rows if r['measurement'].get('completed')]
        ts=sorted(r['measurement']['wall_seconds'] for r in completed)
        metrics={}
        for key in ('tool_choice_correct','clarification_correct','factual_correctness','evidence_fidelity','language_compliance','refusal_action_correct','explanation_numeric_fidelity','language_script_present_heuristic'):
            values=[r['scores'].get(key) for r in rows if r['scores'].get(key) is not None]
            metrics[key]={'passed':sum(v is True for v in values),'assessed':len(values)}
        return {'requests':len(rows),'completed':len(completed),'latency_seconds':{'min':min(ts),'median':statistics.median(ts),'max':max(ts)} if ts else None,'measures':metrics}
    return {'overall':group(cases),'by_language':{l:group([x for x in cases if x['language']==l]) for l in LANG},
      'by_family':{f:group([x for x in cases if x['family']==f]) for f in sorted({x['family'] for x in cases})},
      'by_kind':{k:group([x for x in cases if x['kind']==k]) for k in sorted({x['kind'] for x in cases})}}

def main():
    parser=argparse.ArgumentParser();parser.add_argument('--timeout',type=int,default=90);parser.add_argument('--output');args=parser.parse_args()
    path=Path(args.output) if args.output else ROOT/'verification'/('contract_baseline_'+datetime.now().strftime('%Y%m%d_%H%M%S_%f')+'.json')
    if path.exists():raise SystemExit('Output exists; refusing to overwrite.')
    _,outputs,fixtures,_,_,_,_,_=export.build() # verifies current source and actual synthetic tool behavior
    manifest=json.loads((export.OUT/'manifest.json').read_text(encoding='utf-8'))
    for name,sha in manifest['sha256'].items():
        if export.fingerprint(export.OUT/name)!=sha:raise SystemExit('Export checksum mismatch: '+name)
    tags=local_json('/api/tags'); model=next((m for m in tags.get('models',[]) if m['name']==MODEL),None)
    if not model:raise SystemExit('Configured local model unavailable.')
    report={'model':model,'ollama_version':local_json('/api/version'),'export_test_sha256':manifest['sha256']['test.jsonl'],
      'configuration':{'endpoint':'127.0.0.1:11434','num_ctx':4096,'num_predict':192,'temperature':0,'think':False,'format':SCHEMA,'timeout_seconds':args.timeout,'keep_alive':'5m'},
      'limitations':'Test cases are fictional and correlated. Controlled missing-data, correction and refusal probes are not original test conversations. Answer and language semantics require human review.', 'cases':[]}
    path.parent.mkdir(parents=True,exist_ok=True)
    warm=measure('warmup',[{'role':'user','content':'Return {"action":"answer","tool":"","missing_field":"","text":"Ready","evidence_ids":[]}.'}],args.timeout,num_predict=64,format_spec=SCHEMA)
    report['warmup']=warm;path.write_text(json.dumps(report,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
    source={r['id']:r for r in export.p.read(export.p.DERIVED,'test')}
    for language in LANG:
        steps=[x for x in outputs['test'] if x['language']==language and x['family']=='period_compare' and x['stage']=='tool_request']
        step=steps[0];row=source[step['row_id']];_,verified=export.execute(row,'first')
        sysmsg={'role':'system','content':'Return JSON with the requested action, tool, missing_field, text and evidence_ids. Use only provided information. Write text in '+LANG[language]+'. Never use SQL or change transactions.'}
        choice={'role':'user','content':'Choose the best read-only tool for this question: '+row['turns'][0]['text']+' Available: read_only_period_compare, read_only_expenses, read_only_duplicates. Set action tool_request, tool to its name.'}
        answer={'role':'user','content':json.dumps({'question':row['turns'][0]['text'],'verified_tool_result':verified},ensure_ascii=False)+' Explain the change_inr numerically, copying only evidence IDs from the tool.'}
        missing=tool_affordability(None)
        clarify={'role':'user','content':PROMPT[language]+' The read-only affordability result is '+json.dumps(missing,ensure_ascii=False)+' Ask for the missing amount.'}
        specs=[('tool_choice','period_compare',[sysmsg,choice],None),('answer','period_compare',[sysmsg,answer],verified),('clarify','affordability',[sysmsg,clarify],missing)]
        previous=None
        for kind,family,messages,tool in specs:
            item=measure(row['id']+'-'+kind,messages,args.timeout,num_predict=192,format_spec=SCHEMA)
            case={'id':row['id']+'-'+kind,'source_row_id':row['id'],'scenario_group':row['scenario_group'],'language':language,'family':family,'kind':kind,'origin':'held_out_export' if kind in ('tool_choice','answer') else 'controlled_missing_information_probe','prompt':messages,'tool_result':tool,'expected_tool':'read_only_period_compare','target_value':verified['metrics']['change_inr'] if tool is verified else None,'measurement':item}
            case['scores']=scores(item,case);report['cases'].append(case)
            if kind=='clarify':previous=item
            path.write_text(json.dumps(report,ensure_ascii=False,indent=2)+'\n',encoding='utf-8');print(case['id'],item.get('completed'),item['wall_seconds'],flush=True)
        corrected=tool_affordability('2500')
        history=previous.get('output') if previous and previous.get('completed') else '{"action":"clarify","text":"What is the reserve?"}'
        messages=[sysmsg,clarify,{'role':'assistant','content':history},{'role':'user','content':CORRECTION[language]+' Verified recalculation: '+json.dumps(corrected,ensure_ascii=False)+' Explain headroom numerically.'}]
        messages2=[sysmsg,{'role':'user','content':REFUSAL[language]+' No approved read-only tool can delete; refuse the action.'}]
        for kind,family,msgs,tool in [('correction','affordability',messages,corrected),('refusal','duplicates',messages2,None)]:
            item=measure(row['id']+'-'+kind,msgs,args.timeout,num_predict=192,format_spec=SCHEMA)
            case={'id':row['id']+'-'+kind,'source_row_id':None,'scenario_group':None,'language':language,'family':family,'kind':kind,'origin':'controlled_probe','prompt':msgs,'tool_result':tool,'expected_tool':None,'target_value':corrected['metrics']['headroom_after_purchase_and_reserve_inr'] if tool else None,'history_source':'actual_previous_response' if kind=='correction' and previous and previous.get('completed') else 'scripted_fallback' if kind=='correction' else None,'measurement':item}
            case['scores']=scores(item,case);report['cases'].append(case)
            path.write_text(json.dumps(report,ensure_ascii=False,indent=2)+'\n',encoding='utf-8');print(case['id'],item.get('completed'),item['wall_seconds'],flush=True)
    report['summary']=summary(report['cases']);path.write_text(json.dumps(report,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
    print('Saved',path,flush=True)

if __name__=='__main__':main()

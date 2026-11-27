"""Bounded Ollama-only synthetic evaluation; gold results never enter prompts."""
import argparse
import json
import time
import urllib.request
from datetime import datetime
from collections import Counter, defaultdict
from decimal import Decimal, InvalidOperation
from pathlib import Path
from retail_dataset_pipeline import DERIVED, read, convert_row, digest


def select_cases():
    selected=[]
    for split,family,action,label in [('test','dues','answer','held_out'),('test','sales_vs_cash','answer','held_out'),('train','affordability','clarify','training_clarification_diagnostic')]:
        rows=read(DERIVED,split)
        first=next(r for r in rows if r['language']=='en' and r['family']==family and r['tool_trace'][0]['result']['action']==action)
        group=first['scenario_group']
        selected.extend((r,label) for r in rows if r['scenario_group']==group)
    return selected


def request(payload,timeout):
    req=urllib.request.Request('http://127.0.0.1:11434/api/chat',data=json.dumps(payload,ensure_ascii=False).encode('utf-8'),
        headers={'Content-Type':'application/json'},method='POST')
    with urllib.request.urlopen(req,timeout=timeout) as response:return json.loads(response.read())


def equivalent(expected,actual):
    if not isinstance(actual,dict) or set(expected)!=set(actual):return False
    for key,value in expected.items():
        other=actual[key]
        if value is None or isinstance(value,bool):
            if value!=other:return False
        else:
            try:
                if Decimal(str(value))!=Decimal(str(other)):return False
            except (InvalidOperation,ValueError):
                if str(value)!=str(other):return False
    return True


def numeric_values_match(expected,actual):
    if not isinstance(actual,dict) or len(expected)!=len(actual):return False
    try:
        return sorted(Decimal(str(v)) for v in expected.values())==sorted(Decimal(str(v)) for v in actual.values())
    except (InvalidOperation,ValueError,TypeError):return None


def summarize(results):
    summary={}
    for label in ('held_out','training_clarification_diagnostic'):
        selected=[r for r in results if r['evaluation_group']==label];groups=defaultdict(list)
        for r in selected:groups[r['family']+'/'+r['language']].append(r)
        summary[label]={k:{'cases':len(v),'action_correct':sum(x['action_correct'] for x in v),
          'metric_cases':sum(x['expected_action']=='answer' for x in v),
          'strict_metrics_correct':sum(x.get('strict_metrics_correct') is True for x in v),
          'numeric_values_match':sum(x.get('numeric_values_match') is True for x in v),
          'timeouts':sum(x['error']=='TimeoutError' for x in v),
          'evidence_errors':sum(bool(x.get('evidence_unknown_ids')) for x in v if x['error'] is None),
          'evidence_incomplete':sum(x.get('evidence_complete') is False for x in v if x['error'] is None),
          'evidence_unassessed':sum(x['error'] is not None for x in v)} for k,v in groups.items()}
    return summary


def main():
    parser=argparse.ArgumentParser();parser.add_argument('--model',default='fincopilot-local:latest');parser.add_argument('--timeout',type=int,default=90)
    parser.add_argument('--output',default=None);args=parser.parse_args()
    output=Path(args.output) if args.output else Path('verification')/('retail_dataset_model_evaluation_'+datetime.now().strftime('%Y%m%d_%H%M%S_%f')+'.json')
    if output.exists():raise SystemExit('Output already exists; choose a new file to preserve earlier evaluations.')
    try:
        with urllib.request.urlopen('http://127.0.0.1:11434/api/tags',timeout=5) as response:tags=json.loads(response.read())
    except Exception as exc:
        output.parent.mkdir(parents=True,exist_ok=True)
        output.write_text(json.dumps({'model':args.model,'status':'ollama_unavailable','error':type(exc).__name__},indent=2),encoding='utf-8')
        print('Ollama unavailable:',type(exc).__name__);return
    available={item['name']:item for item in tags.get('models',[])}
    if args.model not in available:raise SystemExit('Requested exact local model name is not installed: '+args.model)
    results=[]
    for row,label in select_cases():
        example=convert_row(row)[0]; prompt=example['prompt']
        messages=prompt+[{'role':'user','content':'Return a JSON object with action (answer or clarify), metrics (an object), evidence_ids (an array of record IDs), and explanation (text). Use only records already supplied. If a needed value is missing, clarify.'}]
        expected=row['tool_trace'][0]['result']; began=time.perf_counter()
        item={'case_id':row['id'],'scenario_group':row['scenario_group'],'family':row['family'],'language':row['language'],
              'evaluation_group':label,'expected_action':expected['action']}
        try:
            data=request({'model':args.model,'messages':messages,'format':'json','stream':False,'think':False,
                'options':{'temperature':0,'num_ctx':4096,'num_predict':384}},args.timeout)
            response=json.loads(data['message']['content']);item['response']=response
            item['action_correct']=response.get('action')==expected['action']
            item['strict_metrics_correct']=equivalent(expected.get('metrics',{}),response.get('metrics')) if expected['action']=='answer' else None
            item['numeric_values_match']=numeric_values_match(expected.get('metrics',{}),response.get('metrics')) if expected['action']=='answer' else None
            actual=response.get('evidence_ids');allowed={r['id'] for r in row['initial_records']}
            item['evidence_unknown_ids']=sorted({str(x) for x in actual if str(x) not in allowed}) if isinstance(actual,list) else ['<missing-or-invalid-list>']
            required=set(expected.get('evidence_ids',expected.get('available_evidence_ids',[])))
            item['evidence_complete']=isinstance(actual,list) and required.issubset(set(map(str,actual)))
            item['clarification_text_present']=bool(str(response.get('explanation','')).strip()) if expected['action']=='clarify' else None
            item['error']=None
        except Exception as exc:item['error']=type(exc).__name__;item['action_correct']=False;item['strict_metrics_correct']=False if expected['action']=='answer' else None
        item['seconds']=round(time.perf_counter()-began,3);results.append(item)
        print(json.dumps({k:item.get(k) for k in ('case_id','evaluation_group','action_correct','strict_metrics_correct','error','seconds')}),flush=True)
    report={'status':'complete','model':args.model,'model_digest':available[args.model].get('digest'),
      'dataset_manifest_sha256':digest(DERIVED/'manifest.json'),'held_out_sample_note':'Two held-out scenarios, each translated into three languages; not independent examples.',
      'clarification_note':'No test rows require clarification. Three train rows from one scenario are a diagnostic, not held-out accuracy.',
      'scoring_note':'Strict metric scoring requires exact metric names and values. Numeric value matching ignores metric names and does not prove semantic correctness. Action scores do not assess explanation quality. Evidence IDs are checked against supplied initial records; clarification quality needs human review.',
      'summary':summarize(results),'results':results}
    output.parent.mkdir(parents=True,exist_ok=True);output.write_text(json.dumps(report,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
    print('Evaluation saved:',output)

if __name__=='__main__':main()

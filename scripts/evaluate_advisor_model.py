"""Evaluate an Ollama model on fictional held-out prompts; save output for review."""
import argparse
import json
import time
import urllib.request
import hashlib
from pathlib import Path


def main():
    parser=argparse.ArgumentParser()
    parser.add_argument('--model',required=True)
    parser.add_argument('--split',choices=['validation','test'],default='test')
    parser.add_argument('--output',required=True)
    parser.add_argument('--scenario',default=None,help='Optional held-out scenario group')
    parser.add_argument('--timeout',type=int,default=60)
    args=parser.parse_args()
    root=Path(__file__).resolve().parents[1]
    path=root/'data'/'advisor_seed_v1'/(args.split+'.jsonl')
    dataset_bytes=path.read_bytes()
    rows=[json.loads(line) for line in dataset_bytes.decode('utf-8').splitlines()]
    if args.scenario:
        rows=[row for row in rows if row['scenario_group']==args.scenario]
        if not rows: raise SystemExit('Scenario not present in selected split')
    results=[]
    for row in rows:
        start=time.perf_counter()
        system=('Answer the fictional retail question using only the supplied synthetic facts. '
                'Ask for missing information and cite the provided evidence identifiers. Do not invent facts. '
                'Return JSON with answer, clarification, and evidence fields.')
        prompt=json.dumps({'question':row['user_messages'][0], 'synthetic_facts':row['independently_computed_tool_results'],
                           'fact_definitions': {'after_purchase': 'Rupees remaining after deducting commitments, the chosen reserve, and the purchase price from available cash.'} if 'after_purchase' in row['independently_computed_tool_results'] else {},
                           'evidence':row['evidence_references'], 'language':row['language']},ensure_ascii=False)
        item={'case':row['id'],'language':row['language'],'scenario':row['scenario_group'],'human_review':'pending'}
        try:
            body={'model':args.model,'messages':[{'role':'system','content':system},{'role':'user','content':prompt}],
                  'format':'json','stream':False,'think':False,'options':{'temperature':0,'num_predict':512}}
            req=urllib.request.Request('http://127.0.0.1:11434/api/chat',data=json.dumps(body).encode(),headers={'Content-Type':'application/json'},method='POST')
            with urllib.request.urlopen(req,timeout=args.timeout) as res: raw=json.loads(res.read())
            item['response']=json.loads(raw['message']['content']); item['failure']=None
        except Exception as exc: item['failure']=type(exc).__name__
        item['seconds']=round(time.perf_counter()-start,3); results.append(item)
        print(json.dumps({'case':item['case'],'failure':item['failure'],'seconds':item['seconds']}),flush=True)
    report={'model':args.model,'split':args.split,'dataset_sha256':hashlib.sha256(dataset_bytes).hexdigest(), 'kind':'fictional held-out model outputs; correctness, clarification and evidence require human review',
            'results':results,'failures':sum(bool(r['failure']) for r in results)}
    out=Path(args.output);out.parent.mkdir(parents=True,exist_ok=True);out.write_text(json.dumps(report,ensure_ascii=False,indent=2),encoding='utf-8')

if __name__=='__main__': main()

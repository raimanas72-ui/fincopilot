"""Measure the two historical legacy-route calls with fictional text only."""
import json
import argparse
from datetime import datetime
from pathlib import Path
from diagnose_ollama_timeout import MODEL, local_json, measure
from services.llm import INTENTS

def main():
    parser=argparse.ArgumentParser();parser.add_argument('--output',default=None);args=parser.parse_args()
    output=Path(args.output) if args.output else Path('verification')/('ollama_legacy_calls_'+datetime.now().strftime('%Y%m%d_%H%M%S_%f')+'.json')
    if output.exists():raise SystemExit('Output exists; preserve the earlier measurement.')
    system=("The question may be in English, Hindi, Kannada, or mixed language. Classify it into exactly one intent: " + ', '.join(sorted(INTENTS)) +
       ". Use daily_briefing for 'what should I focus on today', receivables_top for 'which customers owe me the most', "
       "outstanding_dues for the total customers owe, including 'how much do customers owe me'; use receivables_top only for ranking or identifying customers, "
       'receivables_reminder for drafting a customer payment reminder, and monthly_expenses for top expenses. Only return {"intent":"..."}. Return one valid JSON object.')
    rewrite='Rewrite the provided sentence briefly and plainly. Preserve every digit, currency amount and meaning exactly; add no facts. Output {"answer":"..."}. Return one valid JSON object.'
    prompts=[('historical_classifier',[{'role':'system','content':system},{'role':'user','content':'How much did I spend this month?'}]),
             ('historical_optional_rewrite',[{'role':'system','content':rewrite},{'role':'user','content':'Purchases and expenses in 2026-10 were ₹200.00. Top expense categories: none recorded.'}])]
    tags=local_json('/api/tags');model=next(m for m in tags['models'] if m['name']==MODEL)
    report={'model':MODEL,'model_digest':model.get('digest'),'scope':'Synthetic replay of two requests used by the old legacy route; no ledger data.', 'cases':[]}
    for name,messages in prompts:
        item=measure(name,messages,90,num_predict=512);report['cases'].append(item)
        output.parent.mkdir(parents=True,exist_ok=True);output.write_text(json.dumps(report,ensure_ascii=False,indent=2)+'\n',encoding='utf8')
        print(json.dumps({k:item.get(k) for k in ('case','completed','error','wall_seconds','prompt_tokens','output_tokens','load_seconds','prompt_eval_seconds','generation_seconds')}),flush=True)

if __name__=='__main__':main()

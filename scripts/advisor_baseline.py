"""Measure the unchanged Ollama router with fictional questions, never a live ledger."""
import argparse
import json
import time
import urllib.request
from pathlib import Path

CASES = [
    ('en_total', 'How much do customers owe me?', 'outstanding_dues'),
    ('en_top', 'Which customers owe me the most?', 'receivables_top'),
    ('hi_total', 'ग्राहकों पर कुल कितना बकाया है?', 'outstanding_dues'),
    ('hi_top', 'किन ग्राहकों पर सबसे अधिक बकाया है?', 'receivables_top'),
    ('kn_total', 'ಗ್ರಾಹಕರು ಒಟ್ಟು ಎಷ್ಟು ಬಾಕಿ ನೀಡಬೇಕಿದೆ?', 'outstanding_dues'),
    ('kn_top', 'ಯಾವ ಗ್ರಾಹಕರು ಅತಿ ಹೆಚ್ಚು ಬಾಕಿ ನೀಡಬೇಕಿದೆ?', 'receivables_top'),
]
INTENTS = ['monthly_sales', 'monthly_expenses', 'outstanding_dues', 'cash_flow_summary',
           'gstr2b_reconciliation_status', 'daily_briefing', 'receivables_top',
           'receivables_reminder', 'unknown']


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--model', default='fincopilot-local')
    parser.add_argument('--output', default='verification/advisor_baseline.json')
    parser.add_argument('--timeout', type=int, default=90)
    args = parser.parse_args()
    results = []
    system = ('The question may be in English, Hindi, Kannada, or mixed language. Classify it into exactly one intent: ' + ', '.join(sorted(INTENTS)) +
              ". Use daily_briefing for 'what should I focus on today', receivables_top for 'which customers owe me the most', "
              "outstanding_dues for the total customers owe, including 'how much do customers owe me'; use receivables_top only for ranking or identifying customers, "
              'receivables_reminder for drafting a customer payment reminder, and monthly_expenses for top expenses. '
              'Only return {"intent":"..."}. Return one valid JSON object.')
    for name, question, expected in CASES:
        started = time.perf_counter()
        item = {'case': name, 'expected': expected}
        try:
            payload = {'model': args.model, 'messages': [{'role': 'system', 'content': system},
                       {'role': 'user', 'content': question}], 'format': 'json', 'stream': False,
                       'think': False, 'options': {'temperature': 0, 'num_ctx': 4096, 'num_predict': 512}}
            req = urllib.request.Request('http://127.0.0.1:11434/api/chat', data=json.dumps(payload).encode(),
                                         headers={'Content-Type': 'application/json'}, method='POST')
            with urllib.request.urlopen(req, timeout=args.timeout) as response:
                output = json.loads(response.read())
            item['actual'] = json.loads(output['message']['content']).get('intent')
            item['correct'] = item['actual'] == expected
        except Exception as exc:
            item['error'] = type(exc).__name__
            item['correct'] = False
        item['seconds'] = round(time.perf_counter() - started, 3)
        results.append(item)
        print(json.dumps(item, ensure_ascii=False), flush=True)
    report = {'model': args.model, 'kind': 'synthetic raw model intent routing only (does not measure deterministic pre-routing)', 'results': results,
              'correct': sum(r['correct'] for r in results), 'total': len(results),
              'clarification_quality': 'not measured: existing route has no conversational clarification',
              'evidence_accuracy': 'not measured: no ledger or generated answer was supplied'}
    path = Path(args.output); path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(report, ensure_ascii=False, indent=2), encoding='utf-8')


if __name__ == '__main__':
    main()

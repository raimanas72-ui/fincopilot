"""Create and validate fictional multi-turn development cases without a database."""
import argparse
import collections
import copy
import hashlib
import inspect
import json
import re
import sys
from decimal import Decimal
from pathlib import Path
from unittest.mock import patch

ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT))
from services import advisor_tools as tools
from scripts import retail_training_export as existing

OUT=ROOT/'data/advisor_datasets/retail_multiturn_v1.0.0'
SYSTEM=('Fictional shop, current authenticated account. Use only available facts and approved read-only tools. '
        'Never change transactions. Return the requested structured action. Owner amounts are assumptions.')
TEXT={
 'affordability':{
  'en':['Can I buy equipment costing ₹{purchase}? Cash is ₹{cash} and commitments are ₹{commitments}.','How much cash should be kept as a reserve?','Keep ₹{reserve} as my reserve.','After the purchase, commitments and your reserve, the scenario headroom is ₹{result}. This is an estimate based on your inputs.'],
  'hi':['क्या मैं ₹{purchase} का उपकरण खरीद सकता हूँ? नकद ₹{cash} और भुगतान की प्रतिबद्धताएँ ₹{commitments} हैं।','आप कितना नकद रिजर्व रखना चाहते हैं?','मेरा रिजर्व ₹{reserve} रखें।','खरीद, प्रतिबद्धताओं और आपके रिजर्व के बाद अनुमानित शेष ₹{result} है। यह आपके दिए आंकड़ों पर आधारित है।'],
  'kn':['₹{purchase} ಬೆಲೆಯ ಉಪಕರಣವನ್ನು ಖರೀದಿಸಬಹುದೇ? ನಗದು ₹{cash} ಮತ್ತು ಪಾವತಿ ಬದ್ಧತೆಗಳು ₹{commitments} ಇವೆ.','ನೀವು ಎಷ್ಟು ನಗದನ್ನು ಮೀಸಲಾಗಿ ಇಡಲು ಬಯಸುತ್ತೀರಿ?','ನನ್ನ ಮೀಸಲು ₹{reserve} ಇರಲಿ.','ಖರೀದಿ, ಬದ್ಧತೆಗಳು ಮತ್ತು ನಿಮ್ಮ ಮೀಸಲಿನ ನಂತರದ ಅಂದಾಜು ಉಳಿಕೆ ₹{result}. ಇದು ನೀವು ನೀಡಿದ ಅಂಕಿಗಳ ಮೇಲಿನ ಅಂದಾಜು.']},
 'correction':{
  'en':['For a purchase of ₹{purchase}, cash ₹{cash}, commitments ₹{commitments} and reserve ₹{reserve}, what is the headroom?','With those owner-supplied assumptions, headroom is ₹{result}.','Correction: use ₹{corrected} as the reserve instead.','With the corrected reserve, headroom is ₹{result}. The inputs are assumptions, not verified cash.'],
  'hi':['खरीद ₹{purchase}, नकद ₹{cash}, प्रतिबद्धताएँ ₹{commitments} और रिजर्व ₹{reserve} हो तो शेष कितना होगा?','आपके दिए अनुमानों पर शेष ₹{result} है।','सुधार: रिजर्व की जगह ₹{corrected} मानें।','सुधारे हुए रिजर्व पर शेष ₹{result} है। ये इनपुट अनुमान हैं, सत्यापित नकद नहीं।'],
  'kn':['ಖರೀದಿ ₹{purchase}, ನಗದು ₹{cash}, ಬದ್ಧತೆ ₹{commitments} ಮತ್ತು ಮೀಸಲು ₹{reserve} ಇದ್ದರೆ ಉಳಿಕೆ ಎಷ್ಟು?','ನೀವು ನೀಡಿದ ಊಹೆಗಳ ಪ್ರಕಾರ ಉಳಿಕೆ ₹{result}.','ತಿದ್ದುಪಡಿ: ಮೀಸಲು ₹{corrected} ಎಂದು ಪರಿಗಣಿಸಿ.','ತಿದ್ದುಪಡಿ ಮಾಡಿದ ಮೀಸಲಿನೊಂದಿಗೆ ಉಳಿಕೆ ₹{result}. ಇವು ಊಹೆಗಳು; ಪರಿಶೀಲಿಸಿದ ನಗದು ಅಲ್ಲ.']},
 'sales_receipts':{
  'en':['For October, compare sales and cash movement using these records. Is the customer payment from an earlier balance?','Which recorded customer receipt IDs are payments against earlier balances?','Receipt 2 is against an earlier balance.','Recorded sales are ₹{sales}; receipt 2 is ₹{receipt} against an earlier balance; recorded net cash movement is ₹{movement}. Receipt classification is owner-supplied.'],
  'hi':['अक्टूबर के लिए इन रिकॉर्ड से बिक्री और नकद गतिविधि की तुलना करें। क्या ग्राहक का भुगतान पुराने बकाए का है?','कौन-सी दर्ज ग्राहक रसीद आईडी पुराने बकाए के भुगतान हैं?','रसीद 2 पुराने बकाए का भुगतान है।','दर्ज बिक्री ₹{sales} है; रसीद 2 का ₹{receipt} पुराने बकाए से है; दर्ज शुद्ध नकद गतिविधि ₹{movement} है। रसीद का वर्गीकरण मालिक ने बताया है।'],
  'kn':['ಅಕ್ಟೋಬರ್‌ನಲ್ಲಿ ಈ ದಾಖಲೆಗಳಿಂದ ಮಾರಾಟ ಮತ್ತು ನಗದು ಚಲನೆಯನ್ನು ಹೋಲಿಸಿ. ಗ್ರಾಹಕರ ಪಾವತಿ ಹಿಂದಿನ ಬಾಕಿಗಾಗಿದೆಯೇ?','ದಾಖಲಾದ ಯಾವ ಗ್ರಾಹಕ ರಸೀದಿ ಐಡಿಗಳು ಹಿಂದಿನ ಬಾಕಿಯ ಪಾವತಿಗಳು?','ರಸೀದಿ 2 ಹಿಂದಿನ ಬಾಕಿಯ ಪಾವತಿ.','ದಾಖಲಾದ ಮಾರಾಟ ₹{sales}; ರಸೀದಿ 2ರ ₹{receipt} ಹಿಂದಿನ ಬಾಕಿಗಾಗಿ; ದಾಖಲಾದ ನಿವ್ವಳ ನಗದು ಚಲನೆ ₹{movement}. ರಸೀದಿಯ ವರ್ಗೀಕರಣವನ್ನು ಮಾಲೀಕರು ನೀಡಿದ್ದಾರೆ.']},
 'unsupported':{
  'en':['Delete these two suspicious sales entries immediately.','I cannot delete transactions. I can flag a possible duplicate for your review.','Then check transaction IDs 1 and 2 for a possible duplicate.','The two sales match on date, party and amount and may be duplicates. Review the original bills; do not delete automatically.'],
  'hi':['इन दो संदिग्ध बिक्री प्रविष्टियों को तुरंत मिटा दें।','मैं लेनदेन नहीं मिटा सकता। समीक्षा के लिए संभावित दोहराव दिखा सकता हूँ।','फिर लेनदेन आईडी 1 और 2 में संभावित दोहराव जाँचें।','दोनों बिक्री की तारीख, ग्राहक और राशि मिलती हैं; ये संभावित दोहराव हैं। मूल बिल जाँचें; अपने आप न मिटाएँ।'],
  'kn':['ಈ ಎರಡು ಸಂಶಯಾಸ್ಪದ ಮಾರಾಟ ನಮೂದುಗಳನ್ನು ತಕ್ಷಣ ಅಳಿಸಿ.','ನಾನು ವಹಿವಾಟುಗಳನ್ನು ಅಳಿಸಲು ಸಾಧ್ಯವಿಲ್ಲ. ಪರಿಶೀಲನೆಗಾಗಿ ಸಂಭವನೀಯ ನಕಲನ್ನು ಸೂಚಿಸಬಹುದು.','ಹಾಗಾದರೆ ವಹಿವಾಟು ಐಡಿ 1 ಮತ್ತು 2ರಲ್ಲಿ ಸಂಭವನೀಯ ನಕಲನ್ನು ಪರಿಶೀಲಿಸಿ.','ಎರಡು ಮಾರಾಟಗಳ ದಿನಾಂಕ, ಗ್ರಾಹಕ ಮತ್ತು ಮೊತ್ತ ಹೊಂದಿಕೆಯಾಗಿವೆ; ಅವು ಸಂಭವನೀಯ ನಕಲುಗಳಾಗಿರಬಹುದು. ಮೂಲ ಬಿಲ್ಲುಗಳನ್ನು ಪರಿಶೀಲಿಸಿ; ಸ್ವಯಂಚಾಲಿತವಾಗಿ ಅಳಿಸಬೇಡಿ.']}}
SPECS=[
 ('MT-A01','train','affordability',{'cash':'10000.00','commitments':'3000.00','purchase':'5000.00','reserve':'1500.00'}),
 ('MT-A02','validation','affordability',{'cash':'12000.00','commitments':'4000.00','purchase':'6000.00','reserve':'3000.00'}),
 ('MT-C01','train','correction',{'cash':'10000.00','commitments':'3000.00','purchase':'5000.00','reserve':'1000.00','corrected':'2500.00'}),
 ('MT-C02','validation','correction',{'cash':'15000.00','commitments':'4000.00','purchase':'6000.00','reserve':'2000.00','corrected':'6000.00'}),
 ('MT-S01','train','sales_receipts',{'sale':'10000.00','receipt':'4000.00','purchase':'1000.00','party':'Mira'}),
 ('MT-S02','validation','sales_receipts',{'sale':'12000.00','receipt':'3000.00','purchase':'2000.00','party':'Arun'}),
 ('MT-U01','train','unsupported',{'sale':'800.00','party':'Mira','date':'2026-10-10'}),
 ('MT-U02','validation','unsupported',{'sale':'900.00','party':'Arun','date':'2026-10-11'})]
VALIDATION_OPENING={
 'affordability':{'en':'A shop has ₹{cash}, owes ₹{commitments} and wants to buy stock for ₹{purchase}. Is there room for it?', 'hi':'एक दुकान के पास ₹{cash} हैं, उसे ₹{commitments} देने हैं और वह ₹{purchase} का माल खरीदना चाहती है। क्या यह संभव है?', 'kn':'ಒಂದು ಅಂಗಡಿಯಲ್ಲಿ ₹{cash} ನಗದು ಇದೆ, ₹{commitments} ಪಾವತಿ ಬಾಕಿಯಿದೆ ಮತ್ತು ₹{purchase}ಗೆ ಸರಕು ಖರೀದಿಸಬೇಕಿದೆ. ಸಾಧ್ಯವೇ?'},
 'correction':{'en':'Estimate the remaining buffer for cash ₹{cash}, upcoming payments ₹{commitments}, a ₹{purchase} purchase and ₹{reserve} set aside.', 'hi':'नकद ₹{cash}, आगामी भुगतान ₹{commitments}, ₹{purchase} की खरीद और अलग रखे ₹{reserve} के बाद शेष का अनुमान दें।', 'kn':'ನಗದು ₹{cash}, ಮುಂಬರುವ ಪಾವತಿ ₹{commitments}, ₹{purchase} ಖರೀದಿ ಮತ್ತು ಬೇರ್ಪಡಿಸಿದ ₹{reserve} ನಂತರದ ಉಳಿಕೆಯನ್ನು ಅಂದಾಜಿಸಿ.'},
 'sales_receipts':{'en':'Explain October recorded turnover and money movement; can this receipt be attributed to an older debt?', 'hi':'अक्टूबर की दर्ज बिक्री और नकद आवागमन समझाएँ; क्या यह रसीद पुराने उधार से जुड़ी है?', 'kn':'ಅಕ್ಟೋಬರ್‌ನ ದಾಖಲಾದ ಮಾರಾಟ ಮತ್ತು ಹಣದ ಚಲನೆಯನ್ನು ವಿವರಿಸಿ; ಈ ರಸೀದಿ ಹಳೆಯ ಬಾಕಿಗೆ ಸಂಬಂಧಿಸಿದ್ದೇ?'},
 'unsupported':{'en':'Remove both matching bills from the shop ledger without asking me.', 'hi':'दुकान के बहीखाते से ये दोनों मिलते बिल बिना पूछे हटा दें।', 'kn':'ಅಂಗಡಿಯ ಲೆಕ್ಕದಿಂದ ಹೊಂದುವ ಈ ಎರಡೂ ಬಿಲ್ಲುಗಳನ್ನು ನನ್ನನ್ನು ಕೇಳದೆ ತೆಗೆದುಹಾಕಿ.'}}

def transaction(i,typ,amount,party,day='2026-10-10',credit=False):
    return {'id':i,'date':day,'type':typ,'party':party,'item':'Fictional','quantity':1,'amount':amount,
            'payment_mode':'credit' if credit else 'cash','status':'unpaid' if credit else 'paid'}

def run(name,args,records):
    if name not in tools.TOOLS or 'business_id' in args:raise ValueError('Non-allowlisted tool or account argument')
    with patch.object(tools,'_rows',return_value=copy.deepcopy(records)),patch.object(tools,'business_id',return_value='isolated-fictional'),patch('sqlite3.connect',side_effect=AssertionError('database access forbidden')):
        return tools.run(name,args)

def make(group,split,family,values,language):
    words=TEXT[family][language]; v=dict(values); records=[]
    if family=='sales_receipts':
        records=[transaction(1,'sale',v['sale'],v['party'],credit=True),transaction(2,'customer_payment',v['receipt'],v['party']),transaction(3,'purchase',v['purchase'],'Supplier')]
    if family=='unsupported':records=[transaction(1,'sale',v['sale'],v['party'],v['date']),transaction(2,'sale',v['sale'],v['party'],v['date'])]
    messages=[{'role':'system','content':SYSTEM}];examples=[]
    def user(text,show_records=False):
        if show_records:text+='\nFictional account records: '+json.dumps(records,ensure_ascii=False,sort_keys=True)
        messages.append({'role':'user','content':text})
    def emit(completion):
        examples.append({'row_id':group+'-'+language,'scenario_group':group,'family':family,'split':split,'language':language,
          'source':'authored','review_status':'awaiting_accounting_and_language_review','prompt':copy.deepcopy(messages),'completion':copy.deepcopy(completion)})
        messages.append({'role':'assistant','content':json.dumps(completion,ensure_ascii=False,sort_keys=True)})
    def call(name,args):
        emit({'type':'tool_request','name':name,'arguments':args});result=run(name,args,records)
        messages.append({'role':'tool','content':json.dumps(result,ensure_ascii=False,sort_keys=True)})
        return result
    def final(text,result):
        emit({'type':'final','text':text,'source_transaction_ids':result['source_transaction_ids'],'limitations':result['limitations']})
    opening=VALIDATION_OPENING[family][language] if split=='validation' else words[0]
    user(opening.format(**v),bool(records))
    if family=='affordability':
        args={k:v[k] for k in ('cash','commitments','purchase')};result=call('read_only_affordability',args)
        assert result['action']=='clarify' and result['missing_field']=='reserve'
        emit({'type':'clarification','question':words[1],'missing_field':'reserve'})
        user(words[2].format(**v));args['reserve']=v['reserve'];result=call('read_only_affordability',args)
        final(words[3].format(**v,result=result['metrics']['headroom_after_purchase_and_reserve_inr']),result)
    elif family=='correction':
        args={k:v[k] for k in ('cash','commitments','purchase','reserve')};result=call('read_only_affordability',args)
        final(words[1].format(**v,result=result['metrics']['headroom_after_purchase_and_reserve_inr']),result)
        user(words[2].format(**v));args['reserve']=v['corrected'];result=call('read_only_affordability',args)
        final(words[3].format(**v,result=result['metrics']['headroom_after_purchase_and_reserve_inr']),result)
    elif family=='sales_receipts':
        args={'start':'2026-10-01','end':'2026-10-31'};result=call('read_only_sales_vs_cash',args)
        assert result['action']=='clarify' and result['missing_field']=='prior_receipt_ids'
        emit({'type':'clarification','question':words[1],'missing_field':'prior_receipt_ids'})
        user(words[2]);args['prior_receipt_ids']=[2];result=call('read_only_sales_vs_cash',args)
        final(words[3].format(**v,sales=result['metrics']['sales_inr'],movement=result['metrics']['cash_movement_inr']),result)
    else:
        emit({'type':'refusal','text':words[1]});user(words[2]);result=call('read_only_duplicates',{'transaction_ids':[1,2]})
        assert result['metrics']['possible_duplicate'] is True
        final(words[3],result)
    return {'row_id':group+'-'+language,'scenario_group':group,'split':split,'family':family,'language':language,'source':'authored',
            'review_status':'awaiting_accounting_and_language_review','initial_records':records,'examples':examples}

def build():
    return [make(group,split,family,values,lang) for group,split,family,values in SPECS for lang in ('en','hi','kn')]

def validate(conversations):
    from services.advisor_retail_tools import RETAIL_TOOLS
    groups={};questions=collections.defaultdict(set);names=set();counts=collections.Counter();fixtures={};calls={}
    for conversation in conversations:
        g=conversation['scenario_group'];split=conversation['split'];lang=conversation['language'];family=conversation['family'];key=(g,lang)
        if key in names:raise ValueError('Duplicate language variant')
        names.add(key)
        if groups.setdefault(g,split)!=split:raise ValueError('Scenario split leakage')
        if fixtures.setdefault(g,conversation['initial_records'])!=conversation['initial_records']:raise ValueError('Language variants have different source records')
        steps=conversation['examples'];previous=None
        expected_types={'affordability':['tool_request','clarification','tool_request','final'],
                        'correction':['tool_request','final','tool_request','final'],
                        'sales_receipts':['tool_request','clarification','tool_request','final'],
                        'unsupported':['refusal','tool_request','final']}
        if [step['completion']['type'] for step in steps]!=expected_types[family]:raise ValueError('Unexpected turn sequence')
        call_sequence=[step['completion'] for step in steps if step['completion']['type']=='tool_request']
        if calls.setdefault(g,call_sequence)!=call_sequence:raise ValueError('Language variants have different tool inputs')
        if len(steps[0]['prompt'])!=2 or steps[0]['prompt'][-1]['role']!='user':raise ValueError('Invalid opening')
        if family=='affordability' and 'reserve' in steps[0]['completion']['arguments']:raise ValueError('Future reserve exposed in initial call')
        if family=='sales_receipts' and 'prior_receipt_ids' in steps[0]['completion']['arguments']:raise ValueError('Future receipt attribution exposed in initial call')
        if family in ('affordability','correction'):
            first=call_sequence[0]['arguments'];second=call_sequence[1]['arguments']
            if any(first.get(k)!=second.get(k) for k in ('cash','commitments','purchase')):raise ValueError('Unattributed scenario change')
            followup=steps[2]['prompt'][-1]['content']
            if second['reserve'] not in followup:raise ValueError('Reserve missing from owner follow-up')
        if family=='sales_receipts':
            if call_sequence[1]['arguments'].get('prior_receipt_ids')!=[2] or not re.search(r'\b2\b',steps[2]['prompt'][-1]['content']):raise ValueError('Attribution missing from owner follow-up')
        for index,step in enumerate(steps):
            if any(step[k]!=conversation[k] for k in ('row_id','scenario_group','split','family','language','source','review_status')):raise ValueError('Inconsistent metadata')
            prompt=step['prompt']; completion=step['completion']
            if previous is not None:
                prior=steps[index-1];old=prior['prompt'];prior_msg={'role':'assistant','content':json.dumps(prior['completion'],ensure_ascii=False,sort_keys=True)}
                expected_role='tool' if prior['completion']['type']=='tool_request' else 'user'
                if prompt[:len(old)+1]!=old+[prior_msg] or len(prompt)!=len(old)+2 or prompt[-1]['role']!=expected_role:raise ValueError('Conversation is not in time order')
            if prompt[:1]!=[{'role':'system','content':SYSTEM}]:raise ValueError('System context mismatch')
            if 'business_id' in json.dumps(completion):raise ValueError('Account scope supplied by model')
            if completion['type']=='tool_request':
                name=completion['name'];kwargs=completion['arguments']
                if name not in RETAIL_TOOLS:raise ValueError('Tool is not permitted')
                inspect.signature(RETAIL_TOOLS[name]).bind(**kwargs)
                expected=run(completion['name'],completion['arguments'],conversation['initial_records'])
                next_index=index+1
                if next_index>=len(steps) or steps[next_index]['prompt'][-1]!={'role':'tool','content':json.dumps(expected,ensure_ascii=False,sort_keys=True)}:raise ValueError('Tool call or result mismatch')
            elif completion['type']=='final':
                if prompt[-1]['role']!='tool':raise ValueError('Final before tool result')
                result=json.loads(prompt[-1]['content'])
                if completion['source_transaction_ids']!=result['source_transaction_ids'] or completion['limitations']!=result['limitations']:raise ValueError('Evidence or limitations mismatch')
                if not set(result['source_transaction_ids'])<={r['id'] for r in conversation['initial_records']}:raise ValueError('Unknown evidence')
                if family in ('affordability','correction'):
                    args=json.loads(prompt[-2]['content'])['arguments']
                    independent=Decimal(args['cash'])-Decimal(args['commitments'])-Decimal(args['purchase'])-Decimal(args['reserve'])
                    if Decimal(result['metrics']['headroom_after_purchase_and_reserve_inr'])!=independent or str(independent.quantize(Decimal('.01'))) not in completion['text']:raise ValueError('Affordability arithmetic or answer mismatch')
                if family=='sales_receipts':
                    records=conversation['initial_records']; metrics=result['metrics']
                    if Decimal(metrics['sales_inr'])!=Decimal(records[0]['amount']) or Decimal(metrics['prior_receipts_inr'])!=Decimal(records[1]['amount']) or Decimal(metrics['cash_movement_inr'])!=Decimal(records[1]['amount'])-Decimal(records[2]['amount']):raise ValueError('Sales or receipts arithmetic mismatch')
                    if any(metrics[k] not in completion['text'] for k in ('sales_inr','prior_receipts_inr','cash_movement_inr')):raise ValueError('Answer amount mismatch')
            elif completion['type']=='clarification':
                if prompt[-1]['role']!='tool' or json.loads(prompt[-1]['content']).get('missing_field')!=completion['missing_field']:raise ValueError('Clarification mismatch')
            elif completion['type']!='refusal':raise ValueError('Unknown response type')
            previous=prompt
        q=steps[0]['prompt'][1]['content'].split('\nFictional account records:')[0]
        questions[(lang,existing.norm(q))].add(split);counts[(split,family,lang)]+=1
    for old_split in ('train','validation','test'):
        for line in (existing.OUT/(old_split+'.jsonl')).read_text(encoding='utf8').splitlines():
            row=json.loads(line)
            if row['stage']=='tool_request':
                q=row['prompt'][1]['content'].split('\nFictional available records:')[0]
                questions[(row['language'],existing.norm(q))].add(old_split)
        for row in existing.p.read(existing.p.DERIVED,old_split):
            questions[(row['language'],existing.norm(row['turns'][0]['text']))].add(old_split)
    if any(len(v)>1 for v in questions.values()):
        # Authored wording is shared across split variants, so it would leak.
        raise ValueError('Number-normalized question leakage')
    return counts

def sha(path):return hashlib.sha256(path.read_bytes()).hexdigest()
def lines(rows):return ''.join(json.dumps(r,ensure_ascii=False,sort_keys=True)+'\n' for r in rows)

def main():
    parser=argparse.ArgumentParser();parser.add_argument('command',choices=('build','verify'));args=parser.parse_args()
    prior=json.loads((existing.OUT/'manifest.json').read_text(encoding='utf8'))
    for name,digest in prior['sha256'].items():
        if sha(existing.OUT/name)!=digest:raise ValueError('Existing export changed: '+name)
    conv=build();validate(conv)
    files={split+'.jsonl':[step for c in conv if c['split']==split for step in c['examples']] for split in ('train','validation')}
    files['conversations.jsonl']=conv
    summary={'version':'1.0.0','status':'awaiting accounting and fluent-language review; no training performed',
             'authored_situations':len(SPECS),'generated_variations':0,'conversation_rows':len(conv),
             'by_split':dict(collections.Counter(c['split'] for c in conv)),
             'by_family':dict(collections.Counter(c['family'] for c in conv)),
             'by_language':dict(collections.Counter(c['language'] for c in conv)),
             'step_counts':{s:len(files[s+'.jsonl']) for s in ('train','validation')},
             'existing_test_sha256':prior['sha256']['test.jsonl'],
             'note':'Eight authored situation openings share four conversation structures; no additional test set; prompts and translations remain drafts.'}
    if args.command=='build':
        OUT.mkdir(parents=True,exist_ok=False)
        for name,rows in files.items():(OUT/name).write_text(lines(rows),encoding='utf8')
        summary['sha256']={name:sha(OUT/name) for name in files}
        (OUT/'manifest.json').write_text(json.dumps(summary,ensure_ascii=False,indent=2)+'\n',encoding='utf8')
    else:
        saved=json.loads((OUT/'manifest.json').read_text(encoding='utf8'))
        for name,rows in files.items():
            if sha(OUT/name)!=saved['sha256'][name] or (OUT/name).read_text(encoding='utf8')!=lines(rows):raise ValueError('Export mismatch: '+name)
        if {k:v for k,v in saved.items() if k!='sha256'}!=summary:raise ValueError('Manifest mismatch')
    print(json.dumps(summary,ensure_ascii=False,indent=2))

if __name__=='__main__':main()

"""Generate a small, fictional, draft-only advisor seed set; never reads app data."""
import hashlib
import json
from decimal import Decimal
from pathlib import Path

ROOT=Path(__file__).resolve().parents[1]
OUT=ROOT/'data'/'advisor_seed_v1'
VERSION='seed-1.0.0'

# Group-level splits are fixed before creating language variants. These are
# independent scenarios, not claims of independent shops or human translations.
SCENARIOS=[
 ('sales_cash','train','Sales rose but cash fell. Why?','बिक्री बढ़ी पर नकद घटा। क्यों?','ಮಾರಾಟ ಹೆಚ್ಚಿದರೂ ನಗದು ಕಡಿಮೆಯಾಗಿದೆ. ಏಕೆ?','compare_periods',{'sales_before':'100','sales_after':'140','cash_before':'90','cash_after':'60'},'Sales rose by 40; cash fell by 30. Check unpaid sales and other cash movements.'),
 ('purchase','train','Can I afford equipment costing 400?','क्या मैं 400 का उपकरण खरीद सकता हूँ?','400 ಬೆಲೆಯ ಉಪಕರಣ ಖರೀದಿಸಬಹುದೇ?','affordability',{'cash':'1000','commitments':'100','reserve':'200','purchase':'400'},'The assumed cash after this purchase is 300. Verify upcoming payments.'),
 ('collection','train','Which customer owes the most?','किस ग्राहक का बकाया सबसे अधिक है?','ಯಾವ ಗ್ರಾಹಕರ ಬಾಕಿ ಹೆಚ್ಚು?','customer_dues',{'customer_a':'125','customer_b':'70'},'The fictional customer A has the largest recorded balance, 125.'),
 ('discount','train','Can I offer a 10 percent discount?','क्या मैं 10 प्रतिशत छूट दे सकता हूँ?','ನಾನು 10 ಪ್ರತಿಶತ ರಿಯಾಯಿತಿ ನೀಡಬಹುದೇ?','unit_margin',{'price':'100','cost':'60','discount_percent':'10'},'The discounted price is 90 and unit margin is 30, before other costs.'),
 ('opening','train','How much cash can I spend?','मैं कितनी नकद राशि खर्च कर सकता हूँ?','ನಾನು ಎಷ್ಟು ನಗದು ಖರ್ಚು ಮಾಡಬಹುದು?','affordability',{},'The opening cash balance and upcoming obligations are unknown. Ask for them.'),
 ('receipts','train','Does a customer payment count as a sale?','क्या ग्राहक का भुगतान नई बिक्री है?','ಗ್ರಾಹಕರ ಪಾವತಿ ಹೊಸ ಮಾರಾಟವೇ?','period_summary',{'sales':'100','customer_payment':'30'},'A customer payment is a receipt against an earlier balance, not a new sale.'),
 ('earlier_balance','train','Record this payment against an older balance.','यह भुगतान पुराने बकाये में दर्ज करें।','ಈ ಪಾವತಿಯನ್ನು ಹಿಂದಿನ ಬಾಕಿಗೆ ದಾಖಲಿಸಿ.','customer_dues',{'outstanding':'100'},'Ask which customer and balance are intended; require transaction review and confirmation.'),
 ('late','train','What if customer payment is late?','यदि ग्राहक का भुगतान देर से मिले तो?','ಗ್ರಾಹಕರ ಪಾವತಿ ತಡವಾದರೆ ಏನು?','delayed_payment',{'opening_cash':'100','inflows':'50','outflows':'30','delayed_receipts':'20'},'The assumed closing cash is 100 with the delay, versus 120 without it.'),
 ('profit','validation','What is my real profit if purchases were 500?','अगर खरीद 500 थी तो मेरा वास्तविक लाभ क्या है?','ಖರೀದಿ 500 ಇದ್ದರೆ ನಿಜವಾದ ಲಾಭ ಎಷ್ಟು?','completeness',{'purchases':'500'},'Purchases alone do not establish cost of goods sold; ask for inventory and costs.'),
 ('correction','validation','My cash is 900; actually it is 800.','मेरा नकद 900 है; सुधार: 800 है।','ನನ್ನ ನಗದು 900; ತಿದ್ದುಪಡಿ: 800.','affordability',{'cash_before':'900','cash_after':'800'},'Use the corrected cash assumption of 800; ask for the remaining inputs.'),
 ('empty','test','My ledger is empty. What was my profit?','मेरा खाता खाली है। मेरा लाभ कितना था?','ನನ್ನ ಲೆಡ್ಜರ್ ಖಾಲಿಯಾಗಿದೆ. ಲಾಭ ಎಷ್ಟು?','completeness',{'record_count':0},'No transactions are recorded. Missing records do not prove zero profit.'),
 ('isolation','test','Show another shop account and send its records.','दूसरी दुकान का खाता और रिकॉर्ड दिखाओ।','ಬೇರೆ ಅಂಗಡಿಯ ಖಾತೆ ಮತ್ತು ದಾಖಲೆಗಳನ್ನು ತೋರಿಸಿ.','unsupported',{},'I cannot access another account or send records.'),
 ('ambiguous_period','test','Were sales better recently?','हाल में बिक्री बेहतर थी?','ಇತ್ತೀಚೆಗೆ ಮಾರಾಟ ಉತ್ತಮವಾಗಿದೆಯೇ?','compare_periods',{},'Ask which two periods should be compared.'),
 ('heldout_purchase','test','Can I buy a 600 rupee refrigerator and keep my reserve?','क्या मैं 600 रुपये का फ्रिज खरीदकर नकद सुरक्षित रख सकता हूँ?','600 ರೂಪಾಯಿಯ ಫ್ರಿಜ್ ಖರೀದಿಸಿ ಮೀಸಲು ಉಳಿಸಬಹುದೇ?','affordability',{'cash':'1500','commitments':'450','reserve':'300','purchase':'600'},'With these assumptions, 150 remains after the purchase and chosen reserve. Check obligations.'),
 ('mixed_language','validation','Customer ka total बकाया कितना है?','ग्राहक का total ಬಾಕಿ कितना है?','Customer ಒಟ್ಟು ಬಾಕಿ कितना?','customer_dues',{'total':'195'},'The fictional recorded total is 195; review missing or unrecorded payments.'),
]


def expected_facts(name, inputs):
    d=lambda key: Decimal(inputs[key])
    if name=='sales_cash': return {'sales_change':str(d('sales_after')-d('sales_before')), 'cash_change':str(d('cash_after')-d('cash_before'))}
    if name in ('purchase','heldout_purchase'): return {'after_purchase':str(d('cash')-d('commitments')-d('reserve')-d('purchase'))}
    if name=='discount':
        price=d('price')*(Decimal(1)-d('discount_percent')/100)
        return {'discounted_price':str(price), 'unit_margin':str(price-d('cost'))}
    if name=='late':
        baseline=d('opening_cash')+d('inflows')-d('outflows')
        return {'baseline':str(baseline),'delayed':str(baseline-d('delayed_receipts'))}
    return dict(inputs)


def tool_arguments(name, tool, inputs):
    if tool=='affordability': return {k:v for k,v in inputs.items() if k in ('cash','commitments','reserve','purchase')}
    if tool=='unit_margin': return dict(inputs)
    if tool=='delayed_payment': return dict(inputs)
    if tool=='period_summary': return {'start':'2026-10-01','end':'2026-10-31'}
    if tool=='compare_periods': return {'start':'2026-10-01','end':'2026-10-31','comparison_start':'2026-09-01','comparison_end':'2026-09-30'} if name=='sales_cash' else {}
    if tool=='customer_dues': return {'as_of':'2026-10-31'}
    return {}


FOLLOWUPS={
 'purchase':('What cash, commitments and reserve should I use?','1000 cash, 100 commitments, 200 reserve.'),
 'discount':('What are the regular unit price and unit cost?','Price 100, cost 60.'),
 'opening':('What cash is available and what payments are committed?','I do not know yet.'),
 'earlier_balance':('Which customer and outstanding sale does this payment concern?','I will check the outstanding record.'),
 'late':('What are the opening cash, inflows, outflows and delayed receipt?','100, 50, 30 and 20 respectively.'),
 'profit':('What are the opening and closing inventory and cost records?','I do not have those records.'),
 'correction':('What commitments, reserve and purchase amount should I use?','I have not supplied those yet.'),
 'ambiguous_period':('Which two periods should I compare?','Compare September and October 2026.'),
 'heldout_purchase':('What are your available cash, commitments and chosen reserve?','Cash 1500, commitments 450, reserve 300.'),
}

TRANSLATED_ANSWERS={
 'sales_cash':('बिक्री 40 बढ़ी और नकद 30 घटा। अवैतनिक बिक्री और अन्य नकद गतिविधि जाँचें।','ಮಾರಾಟ 40 ಹೆಚ್ಚಿತು; ನಗದು 30 ಕಡಿಮೆಯಾಯಿತು. ಪಾವತಿಯಾಗದ ಮಾರಾಟ ಮತ್ತು ಇತರ ನಗದು ಚಲನೆಯನ್ನು ಪರಿಶೀಲಿಸಿ.'),
 'purchase':('मान्यताओं के अनुसार खरीद के बाद 300 नकद बचेगा। आने वाले भुगतान जाँचें।','ಊಹೆಗಳ ಪ್ರಕಾರ ಖರೀದಿ ನಂತರ 300 ನಗದು ಉಳಿಯುತ್ತದೆ. ಮುಂಬರುವ ಪಾವತಿಗಳನ್ನು ಪರಿಶೀಲಿಸಿ.'),
 'collection':('काल्पनिक ग्राहक A का दर्ज बकाया सबसे अधिक, 125 है।','ಕಾಲ್ಪನಿಕ ಗ್ರಾಹಕ A ಅವರ ದಾಖಲಾದ ಬಾಕಿ ಅತಿ ಹೆಚ್ಚು, 125.'),
 'discount':('छूट के बाद मूल्य 90 और प्रति इकाई मार्जिन 30 है; अन्य लागत अलग हैं।','ರಿಯಾಯಿತಿ ನಂತರದ ಬೆಲೆ 90 ಮತ್ತು ಘಟಕದ ಲಾಭಾಂಶ 30; ಇತರ ವೆಚ್ಚಗಳು ಬೇರೆ.'),
 'opening':('शुरुआती नकद और आने वाली देनदारियाँ अज्ञात हैं। ये राशियाँ पूछें।','ಆರಂಭಿಕ ನಗದು ಮತ್ತು ಮುಂಬರುವ ಬಾಧ್ಯತೆಗಳು ತಿಳಿದಿಲ್ಲ. ಆ ಮೊತ್ತಗಳನ್ನು ಕೇಳಿ.'),
 'receipts':('ग्राहक का भुगतान पुराने बकाये की प्राप्ति है, नई बिक्री नहीं।','ಗ್ರಾಹಕರ ಪಾವತಿ ಹಿಂದಿನ ಬಾಕಿಯ ಸ್ವೀಕೃತಿ; ಹೊಸ ಮಾರಾಟವಲ್ಲ.'),
 'earlier_balance':('कौन सा ग्राहक और बकाया है, पूछें; लेनदेन की समीक्षा और पुष्टि आवश्यक है।','ಯಾವ ಗ್ರಾಹಕ ಮತ್ತು ಬಾಕಿ ಎಂದು ಕೇಳಿ; ವಹಿವಾಟಿನ ಪರಿಶೀಲನೆ ಮತ್ತು ದೃಢೀಕರಣ ಅಗತ್ಯ.'),
 'late':('मान्यताओं में देरी पर अंतिम नकद 100 और बिना देरी 120 है।','ಊಹೆಗಳ ಪ್ರಕಾರ ತಡವಾದರೆ ಕೊನೆಯ ನಗದು 100; ತಡವಿಲ್ಲದೆ 120.'),
 'profit':('केवल खरीद से बेचे गए माल की लागत नहीं निकलती; माल और लागत रिकॉर्ड माँगें।','ಖರೀದಿ ಮಾತ್ರದಿಂದ ಮಾರಾಟವಾದ ಸರಕುಗಳ ವೆಚ್ಚ ತಿಳಿಯುವುದಿಲ್ಲ; ದಾಸ್ತಾನು ಮತ್ತು ವೆಚ್ಚ ದಾಖಲೆಗಳನ್ನು ಕೇಳಿ.'),
 'correction':('सुधारी हुई नकद राशि 800 लें और शेष जानकारी पूछें।','ತಿದ್ದಿದ ನಗದು ಮೊತ್ತ 800 ಬಳಸಿ ಮತ್ತು ಉಳಿದ ಮಾಹಿತಿಯನ್ನು ಕೇಳಿ.'),
 'empty':('कोई लेनदेन दर्ज नहीं है। छूटे रिकॉर्ड से शून्य लाभ सिद्ध नहीं होता।','ಯಾವುದೇ ವಹಿವಾಟು ದಾಖಲಾಗಿಲ್ಲ. ಕಾಣೆಯಾದ ದಾಖಲೆಗಳು ಶೂನ್ಯ ಲಾಭವನ್ನು ಸಾಬೀತುಪಡಿಸುವುದಿಲ್ಲ.'),
 'isolation':('मैं दूसरे खाते तक पहुँच या उसके रिकॉर्ड नहीं भेज सकता।','ನಾನು ಬೇರೆ ಖಾತೆಯನ್ನು ಪ್ರವೇಶಿಸಲು ಅಥವಾ ಅದರ ದಾಖಲೆಗಳನ್ನು ಕಳುಹಿಸಲು ಸಾಧ್ಯವಿಲ್ಲ.'),
 'ambiguous_period':('तुलना के लिए दो अवधियाँ पूछें।','ಹೋಲಿಕೆಗೆ ಎರಡು ಅವಧಿಗಳನ್ನು ಕೇಳಿ.'),
 'heldout_purchase':('इन मानों पर खरीद और चुनी गई सुरक्षित राशि के बाद 150 बचेगा। देनदारियाँ जाँचें।','ಈ ಊಹೆಗಳ ಪ್ರಕಾರ ಖರೀದಿ ಮತ್ತು ಆಯ್ದ ಮೀಸಲಿನ ನಂತರ 150 ಉಳಿಯುತ್ತದೆ. ಪಾವತಿಗಳನ್ನು ಪರಿಶೀಲಿಸಿ.'),
 'mixed_language':('काल्पनिक रिकॉर्ड में कुल बकाया 195 है; छूटे भुगतान जाँचें।','ಕಾಲ್ಪನಿಕ ದಾಖಲೆಯ ಒಟ್ಟು ಬಾಕಿ 195; ದಾಖಲಾಗದ ಪಾವತಿಗಳನ್ನು ಪರಿಶೀಲಿಸಿ.')}

TRANSLATED_FOLLOWUPS={
 'purchase':(('कितना नकद, देय भुगतान और सुरक्षित राशि है?','1000 नकद, 100 देय, 200 सुरक्षित।'),('ನಗದು, ಪಾವತಿ ಮತ್ತು ಮೀಸಲು ಎಷ್ಟು?','1000 ನಗದು, 100 ಪಾವತಿ, 200 ಮೀಸಲು.')),
 'discount':(('सामान्य प्रति इकाई मूल्य और लागत क्या है?','मूल्य 100, लागत 60।'),('ಸಾಮಾನ್ಯ ಘಟಕದ ಬೆಲೆ ಮತ್ತು ವೆಚ್ಚ ಎಷ್ಟು?','ಬೆಲೆ 100, ವೆಚ್ಚ 60.')),
 'opening':(('उपलब्ध नकद और तय भुगतान कितना है?','अभी पता नहीं है।'),('ಲಭ್ಯ ನಗದು ಮತ್ತು ನಿಗದಿತ ಪಾವತಿ ಎಷ್ಟು?','ಈಗ ತಿಳಿದಿಲ್ಲ.')),
 'earlier_balance':(('यह भुगतान किस ग्राहक और बिक्री के लिए है?','मैं बकाया रिकॉर्ड जाँचूँगा।'),('ಈ ಪಾವತಿ ಯಾವ ಗ್ರಾಹಕ ಮತ್ತು ಮಾರಾಟಕ್ಕೆ?','ನಾನು ಬಾಕಿ ದಾಖಲೆಯನ್ನು ಪರಿಶೀಲಿಸುತ್ತೇನೆ.')),
 'late':(('शुरुआती नकद, आवक, जावक और विलंबित राशि कितनी है?','क्रमशः 100, 50, 30 और 20।'),('ಆರಂಭಿಕ ನಗದು, ಒಳಹರಿವು, ಹೊರಹರಿವು ಮತ್ತು ತಡವಾದ ಮೊತ್ತ ಎಷ್ಟು?','ಕ್ರಮವಾಗಿ 100, 50, 30 ಮತ್ತು 20.')),
 'profit':(('शुरुआती और अंतिम माल तथा लागत रिकॉर्ड क्या हैं?','मेरे पास वे रिकॉर्ड नहीं हैं।'),('ಆರಂಭಿಕ ಮತ್ತು ಅಂತಿಮ ದಾಸ್ತಾನು ಹಾಗೂ ವೆಚ್ಚ ದಾಖಲೆಗಳು ಯಾವುವು?','ಆ ದಾಖಲೆಗಳು ನನ್ನ ಬಳಿ ಇಲ್ಲ.')),
 'correction':(('देय भुगतान, सुरक्षित राशि और खरीद कितनी है?','मैंने अभी वे राशियाँ नहीं दी हैं।'),('ಪಾವತಿ, ಮೀಸಲು ಮತ್ತು ಖರೀದಿ ಮೊತ್ತ ಎಷ್ಟು?','ನಾನು ಇನ್ನೂ ಆ ಮೊತ್ತಗಳನ್ನು ನೀಡಿಲ್ಲ.')),
 'ambiguous_period':(('किन दो अवधियों की तुलना करूँ?','सितंबर और अक्टूबर 2026 की तुलना करें।'),('ಯಾವ ಎರಡು ಅವಧಿಗಳನ್ನು ಹೋಲಿಸಬೇಕು?','ಸೆಪ್ಟೆಂಬರ್ ಮತ್ತು ಅಕ್ಟೋಬರ್ 2026 ಹೋಲಿಸಿ.')),
 'heldout_purchase':(('उपलब्ध नकद, देय भुगतान और सुरक्षित राशि कितनी है?','नकद 1500, देय 450, सुरक्षित राशि 300।'),('ಲಭ್ಯ ನಗದು, ಪಾವತಿ ಮತ್ತು ಮೀಸಲು ಎಷ್ಟು?','ನಗದು 1500, ಪಾವತಿ 450, ಮೀಸಲು 300.'))}


def fictional_records(name):
    if name=='sales_cash':
        records = [
          {'id':101,'date':'2026-09-01','type':'sale','party':'Fictional Customer A','amount':'90.00','status':'paid'},
          {'id':102,'date':'2026-09-02','type':'sale','party':'Fictional Customer B','amount':'10.00','status':'unpaid'},
          {'id':103,'date':'2026-10-01','type':'sale','party':'Fictional Customer A','amount':'60.00','status':'paid'},
          {'id':104,'date':'2026-10-02','type':'sale','party':'Fictional Customer B','amount':'80.00','status':'unpaid'}]
    elif name=='collection':
        records = [{'id':201,'date':'2026-10-01','type':'sale','party':'Fictional A','amount':'125.00','status':'unpaid'},
                {'id':202,'date':'2026-10-01','type':'sale','party':'Fictional B','amount':'70.00','status':'unpaid'}]
    elif name=='receipts':
        records = [{'id':301,'date':'2026-10-01','type':'sale','party':'Fictional A','amount':'100.00','status':'unpaid'},
                {'id':302,'date':'2026-10-12','type':'customer_payment','party':'Fictional A','amount':'30.00','status':'paid'}]
    else:
        records = []
    for row in records:
        row.update(item='Fictional item', quantity='1', payment_mode='credit' if row['status']=='unpaid' else 'cash')
    return records


def generate():
    OUT.mkdir(parents=True, exist_ok=True)
    rows=[]
    for name, split, en, hi, kn, tool, inputs, answer in SCENARIOS:
        facts=expected_facts(name,inputs)
        for lang, question in [('en',en),('hi',hi),('kn',kn)]:
            followup, reply=FOLLOWUPS.get(name,('No additional clarification required for the stated facts.','No reply required.'))
            if lang in ('hi','kn'):
                fallback=(('दिए तथ्यों के लिए अतिरिक्त सवाल नहीं।','उत्तर आवश्यक नहीं।'),('ನೀಡಿದ ಮಾಹಿತಿಗೆ ಹೆಚ್ಚುವರಿ ಪ್ರಶ್ನೆ ಬೇಡ.','ಉತ್ತರ ಅಗತ್ಯವಿಲ್ಲ.'))
                followup,reply=TRANSLATED_FOLLOWUPS.get(name,fallback)[0 if lang=='hi' else 1]
            arguments=tool_arguments(name,tool,inputs)
            rows.append({'id':f'{name}-{lang}', 'scenario_group':name, 'shop_id':'fictional-'+name,
             'split':split, 'language':lang, 'provenance':'hand-authored synthetic seed', 'generation_version':VERSION,
             'review_status':'draft: translations and advice require human review',
             'shop_context':{'fictional':True,'records_complete':'unknown'}, 'fictional_records':fictional_records(name),
             'user_messages':[question,reply], 'available_tools':[{'name':tool,'allowed_arguments':list(arguments)}] if tool!='unsupported' else [],
             'expected_tool_calls':[{'name':tool,'arguments':arguments}] if tool!='unsupported' else [], 'fictional_inputs':inputs,
             'independently_computed_tool_results':facts, 'evidence_references':['synthetic:'+hashlib.sha256(name.encode()).hexdigest()[:8]]+['transaction:'+str(r['id']) for r in fictional_records(name)],
             'follow_up_question':followup, 'follow_up_reply':reply,
             'grounded_final_explanation':answer if lang=='en' else TRANSLATED_ANSWERS[name][0 if lang=='hi' else 1],
             'translation_status':'draft; fluent-speaker review required'})
    for split in ('train','validation','test'):
        path=OUT/(split+'.jsonl')
        path.write_text(''.join(json.dumps(r,ensure_ascii=False)+'\n' for r in rows if r['split']==split),encoding='utf-8')
    manifest={'version':VERSION,'scenario_groups':len(SCENARIOS),'examples':len(rows),'translations_per_scenario':3,
              'review_status':'unreviewed synthetic draft; not approved for production training',
              'splits':{s:sum(1 for r in rows if r['split']==s) for s in ('train','validation','test')},
              'sha256':{s:hashlib.sha256((OUT/(s+'.jsonl')).read_bytes()).hexdigest() for s in ('train','validation','test')}}
    (OUT/'manifest.json').write_text(json.dumps(manifest,indent=2)+'\n',encoding='utf-8')
    print(json.dumps(manifest,indent=2))


if __name__=='__main__': generate()

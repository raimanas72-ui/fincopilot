"""Bounded, read-only conversation routes for the additional retail tools."""
import re
from datetime import date, timedelta
from services import advisor_tools as tools

TEXT={
 'en':{'cash':'What is the current cash balance?', 'weekly':'What is the historic weekly cash outflow?', 'runway':'Cash runway at the supplied historic outflow:', 'supplier':'Supply each recorded unpaid purchase ID and its due date as ID:YYYY-MM-DD.', 'supplier_payment_allocations':'Recorded supplier payments are not linked to individual purchases; review their allocation before calculating overdue balances.', 'profit_cost':'What is the cost-of-goods-sold amount? Purchases alone are not cost-of-goods sold.', 'profit_confirm':'Are the stock and cost records complete? Answer yes or no.', 'profit_no':'A reliable result is unknown until complete stock and cost records are available.', 'profit_result':'Estimated operating result using your supplied cost:', 'duplicates':'Possible duplicate sales are review flags only; no transaction has been deleted.', 'receipts':'Which recorded customer payment IDs are receipts against earlier sales? Enter comma-separated IDs, or none if there are none.', 'dues_alloc':'Enter each recorded receipt allocation as payment ID:sale ID:amount. Use comma-separated entries; the ledger does not store these links.', 'dues_result':'Recorded outstanding total:', 'invalid':'The supplied value or transaction ID is invalid for this account.', 'zero':'No recorded balance is not proof of zero. Confirm records are complete before treating it as zero.', 'sales_result':'Recorded sales, earlier receipts and cash movement:', 'review':'Inputs are assumptions where indicated; check the source records.'},
 'hi':{'cash':'अभी नकद शेष कितना है?', 'weekly':'पिछला साप्ताहिक नकद खर्च कितना है?', 'runway':'दिए गए पिछले खर्च पर नकद कितने सप्ताह चलेगा:', 'supplier':'हर अवैतनिक खरीद ID और देय तारीख ID:YYYY-MM-DD में दें।', 'supplier_payment_allocations':'दर्ज आपूर्तिकर्ता भुगतान किसी खरीद से जुड़े नहीं हैं; अतिदेय राशि से पहले आवंटन जाँचें।', 'profit_cost':'बेचे गए माल की लागत कितनी है? खरीद अपने आप बेचे गए माल की लागत नहीं है।', 'profit_confirm':'क्या माल और लागत रिकॉर्ड पूरे हैं? हाँ या नहीं कहें।', 'profit_no':'पूरे माल और लागत रिकॉर्ड के बिना विश्वसनीय परिणाम अज्ञात है।', 'profit_result':'आपकी दी लागत से अनुमानित परिचालन परिणाम:', 'duplicates':'संभावित दोहराव केवल समीक्षा संकेत हैं; कोई लेनदेन हटाया नहीं गया।', 'receipts':'कौन से दर्ज ग्राहक भुगतान पुराने बकाये के हैं? अल्पविराम से ID दें, या कोई नहीं लिखें।', 'dues_alloc':'दर्ज भुगतान आवंटन भुगतान ID:बिक्री ID:राशि में दें। एक से अधिक को अल्पविराम से अलग करें।', 'dues_result':'दर्ज बकाया कुल:', 'invalid':'दिया मान या लेनदेन ID इस खाते के लिए अमान्य है।', 'zero':'कोई दर्ज बकाया शून्य का प्रमाण नहीं है। पहले रिकॉर्ड पूरे होने की पुष्टि करें।', 'sales_result':'दर्ज बिक्री, पुराने भुगतान और नकद प्रवाह:', 'review':'जहाँ बताया है वहाँ मान्यताएँ आपकी हैं; स्रोत रिकॉर्ड जाँचें।'},
 'kn':{'cash':'ಪ್ರಸ್ತುತ ನಗದು ಶಿಲ್ಕು ಎಷ್ಟು?', 'weekly':'ಹಿಂದಿನ ಸಾಪ್ತಾಹಿಕ ನಗದು ಹೊರಹರಿವು ಎಷ್ಟು?', 'runway':'ನೀಡಿದ ಹಿಂದಿನ ಹೊರಹರಿವಿನ ಪ್ರಕಾರ ನಗದು ಅವಧಿ:', 'supplier':'ಪ್ರತಿ ಪಾವತಿಯಾಗದ ಖರೀದಿ ID ಮತ್ತು ದಿನಾಂಕವನ್ನು ID:YYYY-MM-DD ರೂಪದಲ್ಲಿ ನೀಡಿ.', 'supplier_payment_allocations':'ದಾಖಲಾದ ಪೂರೈಕೆದಾರರ ಪಾವತಿಗಳು ನಿರ್ದಿಷ್ಟ ಖರೀದಿಗೆ ಜೋಡಿಸಲಾಗಿಲ್ಲ; ಬಾಕಿ ಲೆಕ್ಕದ ಮೊದಲು ಹಂಚಿಕೆ ಪರಿಶೀಲಿಸಿ.', 'profit_cost':'ಮಾರಾಟವಾದ ಸರಕುಗಳ ವೆಚ್ಚ ಎಷ್ಟು? ಖರೀದಿ ಸ್ವಯಂಚಾಲಿತವಾಗಿ ಈ ವೆಚ್ಚವಲ್ಲ.', 'profit_confirm':'ದಾಸ್ತಾನು ಮತ್ತು ವೆಚ್ಚ ದಾಖಲೆಗಳು ಸಂಪೂರ್ಣವೇ? ಹೌದು ಅಥವಾ ಇಲ್ಲ ಎಂದು ಉತ್ತರಿಸಿ.', 'profit_no':'ಸಂಪೂರ್ಣ ದಾಸ್ತಾನು ಮತ್ತು ವೆಚ್ಚ ದಾಖಲೆಗಳಿಲ್ಲದೆ ವಿಶ್ವಾಸಾರ್ಹ ಫಲಿತಾಂಶ ತಿಳಿದಿಲ್ಲ.', 'profit_result':'ನೀವು ನೀಡಿದ ವೆಚ್ಚದ ಆಧಾರದ ಅಂದಾಜು ಕಾರ್ಯಾಚರಣಾ ಫಲಿತಾಂಶ:', 'duplicates':'ಸಂಭಾವ್ಯ ನಕಲುಗಳು ಪರಿಶೀಲನಾ ಸೂಚನೆಗಳು ಮಾತ್ರ; ಯಾವುದೇ ವಹಿವಾಟನ್ನು ಅಳಿಸಲಾಗಿಲ್ಲ.', 'receipts':'ಯಾವ ದಾಖಲಾದ ಗ್ರಾಹಕ ಪಾವತಿಗಳು ಹಿಂದಿನ ಬಾಕಿಗೆ ಸೇರಿವೆ? ID ಗಳನ್ನು ಅಲ್ಪವಿರಾಮದಿಂದ ನೀಡಿ ಅಥವಾ ಯಾವುದೂ ಇಲ್ಲ ಎಂದು ಹೇಳಿ.', 'dues_alloc':'ದಾಖಲಾದ ಪಾವತಿ ಹಂಚಿಕೆಯನ್ನು ಪಾವತಿ ID:ಮಾರಾಟ ID:ಮೊತ್ತ ರೂಪದಲ್ಲಿ ನೀಡಿ. ಹಲವು ಇದ್ದರೆ ಅಲ್ಪವಿರಾಮದಿಂದ ಬೇರ್ಪಡಿಸಿ.', 'dues_result':'ದಾಖಲಾದ ಒಟ್ಟು ಬಾಕಿ:', 'invalid':'ನೀಡಿದ ಮೌಲ್ಯ ಅಥವಾ ವಹಿವಾಟಿನ ID ಈ ಖಾತೆಗೆ ಅಮಾನ್ಯವಾಗಿದೆ.', 'zero':'ದಾಖಲಾದ ಬಾಕಿ ಇಲ್ಲದಿರುವುದು ಶೂನ್ಯಕ್ಕೆ ಸಾಕ್ಷಿಯಲ್ಲ. ಮೊದಲು ದಾಖಲೆಗಳು ಸಂಪೂರ್ಣವೆಂದು ದೃಢಪಡಿಸಿ.', 'sales_result':'ದಾಖಲಾದ ಮಾರಾಟ, ಹಿಂದಿನ ಪಾವತಿಗಳು ಮತ್ತು ನಗದು ಚಲನೆ:', 'review':'ಸೂಚಿಸಿದಲ್ಲಿ ಮೌಲ್ಯಗಳು ನಿಮ್ಮ ಊಹೆಗಳು; ಮೂಲ ದಾಖಲೆಗಳನ್ನು ಪರಿಶೀಲಿಸಿ.'}}


METRICS={
 'en':{'sales_inr':'Sales','prior_receipts_inr':'Earlier-balance receipts','cash_movement_inr':'Recorded cash movement','undefined':'Unknown; recorded weekly outflow is zero.','no_overdue':'No recorded overdue supplier bills with the supplied due dates.'},
 'hi':{'sales_inr':'बिक्री','prior_receipts_inr':'पुराने बकाये से प्राप्ति','cash_movement_inr':'दर्ज नकद प्रवाह','undefined':'अज्ञात; दर्ज साप्ताहिक खर्च शून्य है।','no_overdue':'दी गई तारीखों पर कोई दर्ज आपूर्तिकर्ता बिल अतिदेय नहीं है।'},
 'kn':{'sales_inr':'ಮಾರಾಟ','prior_receipts_inr':'ಹಿಂದಿನ ಬಾಕಿಯ ಸ್ವೀಕೃತಿ','cash_movement_inr':'ದಾಖಲಾದ ನಗದು ಚಲನೆ','undefined':'ತಿಳಿದಿಲ್ಲ; ದಾಖಲಾದ ಸಾಪ್ತಾಹಿಕ ಹೊರಹರಿವು ಶೂನ್ಯ.','no_overdue':'ನೀಡಿದ ದಿನಾಂಕಗಳ ಪ್ರಕಾರ ದಾಖಲಾದ ಪೂರೈಕೆದಾರರ ಬಿಲ್ ಮಿತಿಮೀರಿಲ್ಲ.'}}
CONFIRM_ZERO={'en':'Are the customer records complete? Answer yes or no.','hi':'क्या ग्राहक रिकॉर्ड पूरे हैं? हाँ या नहीं कहें।','kn':'ಗ್ರಾಹಕರ ದಾಖಲೆಗಳು ಸಂಪೂರ್ಣವೇ? ಹೌದು ಅಥವಾ ಇಲ್ಲ ಎಂದು ಉತ್ತರಿಸಿ.'}
TRUNCATED={'en':'Only the first 250 records are shown; review the ledger for the rest.','hi':'केवल पहले 250 रिकॉर्ड दिखाए गए हैं; बाकी के लिए लेजर देखें।','kn':'ಮೊದಲ 250 ದಾಖಲೆಗಳನ್ನು ಮಾತ್ರ ತೋರಿಸಲಾಗಿದೆ; ಉಳಿದವುಗಳಿಗೆ ಲೆಡ್ಜರ್ ನೋಡಿ.'}


def _bounds(month):
    start=date.fromisoformat(month+'-01'); end=date(start.year+1,1,1) if start.month==12 else date(start.year,start.month+1,1)
    return start.isoformat(),(end-timedelta(days=1)).isoformat()


def dispatch(state,text,month,lang):
    """Return None if another existing route should handle the message."""
    copy=TEXT[lang]; lower=text.casefold();flow=state.get('retail_flow')
    if not flow:
        if re.search(r'\b(?:duplicate|duplicated|twice)\b|दोहर|नकली प्रविष्टि|ನಕಲು|ಎರಡು ಬಾರಿ',lower):flow={'type':'duplicates'}
        elif re.search(r'\b(?:supplier|vendor)\b|आपूर्तिकर्ता|ಪೂರೈಕೆದಾರ',lower) and re.search(r'\b(?:due|overdue|bill|payment)\b|बकाय|भुगतान|ಬಾಕಿ|ಪಾವತಿ',lower):flow={'type':'supplier_due','due_dates':{}}
        elif re.search(r'\b(?:runway|cash cover)\b|नकद.*सप्ताह|ನಗದು.*ವಾರ',lower):flow={'type':'cash_runway','cash':None,'weekly_outflow':None,'waiting':None}
        elif re.search(r'\bprofit\b|मुनाफ|लाभ|ಲಾಭ',lower):flow={'type':'profit','cost_of_goods_sold':None,'records_complete':None,'waiting':None}
        elif re.search(r'\b(?:sales|sale)\b|बिक्री|ಮಾರಾಟ',lower) and re.search(r'\b(?:receipt|receipts|cash)\b|प्राप्त|नकद|ಸ್ವೀಕೃತಿ|ನಗದು',lower) and not re.search(r'\b(?:compare|previous|last|rising|falling)\b|तुलना|पिछल|ಹೋಲಿಕೆ|ಹಿಂದಿನ',lower):flow={'type':'sales_vs_cash','waiting':None}
        elif re.search(r'\bcustomers?\b|ग्राहक|ಗ್ರಾಹಕ|ಗಿರಾಕಿ',lower) and re.search(r'\b(?:owe|dues?|outstanding|balance)\b|बकाय|बाकी|देना|ಬಾಕಿ|ನೀಡಬೇಕ|ಕೊಡಬೇಕ',lower) and not re.search(r'\b(?:which|who|most|top|largest)\b|कौन|किस|सबसे|ಯಾವ|ಹೆಚ್ಚು',lower):flow={'type':'dues','allocations':list(state.get('dues_allocations',[])),'waiting':None}
        else:return None
    kind=flow['type']; state['retail_flow']=flow
    try:
        if kind=='duplicates':
            facts=tools.run('read_only_duplicates',{});state['retail_flow']=None
            return {'text':copy['duplicates']+'\n'+str(facts['metrics']['pairs']), 'facts':facts}
        if kind=='cash_runway':
            if flow['waiting']:
                match=re.fullmatch(r'\s*(?:₹\s*)?(\d[\d,]*(?:\.\d+)?)\s*',text)
                if not match:return {'text':copy['invalid'],'facts':None}
                flow[flow['waiting']]=match.group(1).replace(',','')
            facts=tools.run('read_only_cash_runway',{'cash':flow['cash'],'weekly_outflow':flow['weekly_outflow']})
            if facts['action']=='clarify':
                flow['waiting']='cash' if facts['missing_field']=='cash_balance' else 'weekly_outflow'
                return {'text':copy['cash' if flow['waiting']=='cash' else 'weekly'],'facts':facts}
            state['retail_flow']=None;value=facts['metrics']['runway_weeks_at_historic_outflow']
            return {'text':copy['runway']+' '+(str(value) if value is not None else METRICS[lang]['undefined'])+'\n'+copy['review'],'facts':facts}
        if kind=='supplier_due':
            for ident,when in re.findall(r'(\d+)\s*:\s*(\d{4}-\d{2}-\d{2})',text):flow['due_dates'][ident]=when
            facts=tools.run('read_only_supplier_due',{'due_dates':flow['due_dates']})
            if facts['action']=='clarify':
                records=[r for r in tools._rows() if r['type']=='purchase' and r['status']=='unpaid']
                instruction=copy.get(facts['missing_field'],copy['supplier'] if records else copy['zero'])
                lines=[f"#{r['id']} · {r['party']} · ₹{tools.money(r['amount'])}" for r in records[:250]]
                if len(records)>250:lines.append(TRUNCATED[lang])
                return {'text':instruction+'\n'+'\n'.join(lines),'facts':facts}
            state['retail_flow']=None;oldest=facts['metrics']['oldest_overdue_supplier']
            return {'text':(copy['dues_result']+' ₹'+facts['metrics']['overdue_total_inr']+' · '+oldest if oldest else METRICS[lang]['no_overdue'])+'\n'+copy['review'],'facts':facts}
        if kind=='profit':
            if flow['waiting']=='cost':
                match=re.fullmatch(r'\s*(?:₹\s*)?(\d[\d,]*(?:\.\d+)?)\s*',text)
                if not match:return {'text':copy['invalid'],'facts':None}
                flow['cost_of_goods_sold']=match.group(1).replace(',','');flow['waiting']='confirmation'
                return {'text':copy['profit_confirm'],'facts':None}
            if flow['waiting']=='confirmation':
                if lower.strip() in ('yes','y','हाँ','हां','ಹೌದು'):flow['records_complete']=True
                elif lower.strip() in ('no','n','नहीं','नही','ಇಲ್ಲ'):
                    state['retail_flow']=None;return {'text':copy['profit_no'],'facts':None}
                else:return {'text':copy['profit_confirm'],'facts':None}
            if flow['cost_of_goods_sold'] is None:
                flow['waiting']='cost';return {'text':copy['profit_cost'],'facts':None}
            start,end=_bounds(month);facts=tools.run('read_only_profit',{'start':start,'end':end,'cost_of_goods_sold':flow['cost_of_goods_sold'],'records_complete':flow['records_complete']})
            state['retail_flow']=None;return {'text':copy['profit_result']+' ₹'+facts['metrics']['estimated_operating_result_inr']+'\n'+copy['review'],'facts':facts}
        if kind=='sales_vs_cash':
            ids=None
            if flow['waiting']:
                if lower.strip() in ('none','no','कोई नहीं','नहीं','ಯಾವುದೂ ಇಲ್ಲ','ಇಲ್ಲ'):ids=[]
                elif re.fullmatch(r'\s*\d+(?:\s*,\s*\d+)*\s*',text):ids=[int(x.strip()) for x in text.split(',')]
                else:return {'text':copy['invalid'],'facts':None}
            start,end=_bounds(month);facts=tools.run('read_only_sales_vs_cash',{'start':start,'end':end,'prior_receipt_ids':ids})
            if facts['action']=='clarify':
                flow['waiting']='receipts';payments=[r for r in tools._rows() if r['type']=='customer_payment' and start<=r['date']<=end]
                lines=[f"#{r['id']} · {r['party']} · ₹{tools.money(r['amount'])}" for r in payments[:250]]
                if len(payments)>250:lines.append(TRUNCATED[lang])
                return {'text':copy['receipts']+'\n'+'\n'.join(lines),'facts':facts}
            state['retail_flow']=None
            return {'text':copy['sales_result']+'\n'+'\n'.join(METRICS[lang][k]+': ₹'+str(v) for k,v in facts['metrics'].items())+'\n'+copy['review'],'facts':facts}
        if kind=='dues':
            if flow['waiting']=='record_completeness':
                if lower.strip() in ('yes','y','हाँ','हां','ಹೌದು'):flow['records_complete']=True
                elif lower.strip() in ('no','n','नहीं','नही','ಇಲ್ಲ'):
                    state['retail_flow']=None;return {'text':copy['zero'],'facts':None}
                else:return {'text':CONFIRM_ZERO[lang],'facts':None}
            if flow['waiting']=='receipt_allocations':
                pairs=re.findall(r'(\d+)\s*:\s*(\d+)\s*:\s*(\d+(?:\.\d+)?)',text)
                if not pairs:return {'text':copy['invalid'],'facts':None}
                accumulated={(str(x['payment_id']),str(x['sale_id'])):x for x in flow['allocations']}
                accumulated.update({(a,b):{'payment_id':a,'sale_id':b,'amount':c} for a,b,c in pairs})
                flow['allocations']=list(accumulated.values())
            facts=tools.run('read_only_dues',{'allocations':flow['allocations'],'records_complete':flow.get('records_complete',False)})
            state['dues_allocations']=list(flow['allocations'])
            if facts.get('missing_field')=='receipt_allocations':
                flow['waiting']='receipt_allocations'
                lines=[f"#{r['transaction_id']} · {r['customer']}" for r in facts['open_invoices']]
                if facts.get('open_invoices_truncated') or facts.get('unallocated_payment_ids_truncated'):lines.append(TRUNCATED[lang])
                return {'text':copy['dues_alloc']+'\n'+str(facts.get('unallocated_payment_ids',[]))+'\n'+'\n'.join(lines),'facts':facts}
            if facts.get('missing_field')=='record_completeness':
                flow['waiting']='record_completeness';return {'text':copy['zero']+' '+CONFIRM_ZERO[lang],'facts':facts}
            state['retail_flow']=None
            if facts['metrics'].get('outstanding_total_inr') is None:return {'text':copy['zero'],'facts':facts}
            return {'text':copy['dues_result']+' ₹'+facts['metrics']['outstanding_total_inr']+'\n'+copy['review'],'facts':facts}
    except (ValueError,TypeError):return {'text':copy['invalid'],'facts':None}
    return None

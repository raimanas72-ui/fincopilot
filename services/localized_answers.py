"""Deterministic translations from verified structured results only."""
import re
from agents.sales_advisor import money

TOPIC_LABELS = {
    'monthly_sales': ('Monthly sales', 'मासिक बिक्री', 'ಮಾಸಿಕ ಮಾರಾಟ'),
    'monthly_expenses': ('Monthly spending', 'मासिक खर्च', 'ಮಾಸಿಕ ವೆಚ್ಚ'),
    'outstanding_dues': ('Total customer dues', 'कुल ग्राहक बकाया', 'ಒಟ್ಟು ಗ್ರಾಹಕರ ಬಾಕಿ'),
    'cash_flow_summary': ('Cash flow', 'नकदी प्रवाह', 'ನಗದು ಹರಿವು'),
    'gstr2b_reconciliation_status': ('GSTR-2B review status', 'GSTR-2B समीक्षा की स्थिति', 'GSTR-2B ಪರಿಶೀಲನೆಯ ಸ್ಥಿತಿ'),
    'daily_briefing': ('Daily briefing', 'दैनिक सारांश', 'ದೈನಂದಿನ ಸಾರಾಂಶ'),
    'receivables_top': ('Customers with highest dues', 'सबसे अधिक बकाये वाले ग्राहक', 'ಹೆಚ್ಚಿನ ಬಾಕಿಯಿರುವ ಗ್ರಾಹಕರು'),
    'receivables_reminder': ('Payment reminder', 'भुगतान अनुस्मारक', 'ಪಾವತಿ ಜ್ಞಾಪನೆ'),
    'unknown': ('Unrecognized question', 'प्रश्न पहचाना नहीं गया', 'ಪ್ರಶ್ನೆಯನ್ನು ಗುರುತಿಸಲಾಗಿಲ್ಲ'),
}

def topic_label(intent, language):
    labels = TOPIC_LABELS.get(intent, TOPIC_LABELS['unknown'])
    return labels[{'en': 0, 'hi': 1, 'kn': 2}.get(language, 0)]


def requested_language(text):
    text = str(text).casefold()
    if re.search(r'\b(?:in|explain in)\s+hindi\b|हिंदी में|हिन्दी में', text): return 'hi'
    if re.search(r'\b(?:in|explain in)\s+kannada\b|ಕನ್ನಡದಲ್ಲಿ', text): return 'kn'
    if re.search(r'\b(?:in|explain in)\s+english\b', text): return 'en'
    return None


def render(intent, result, original, language):
    if language not in ('hi','kn'):
        return original, 'en'
    if result.get('future_period'):
        return (('चुना महीना भविष्य में है। वर्तमान या पिछला महीना चुनें।' if language=='hi' else 'ಆಯ್ದ ತಿಂಗಳು ಭವಿಷ್ಯದಲ್ಲಿದೆ. ಪ್ರಸ್ತುತ ಅಥವಾ ಹಿಂದಿನ ತಿಂಗಳನ್ನು ಆಯ್ಕೆಮಾಡಿ.'),language)
    if intent == 'monthly_sales' and 'sales_inr' in result:
        from services.locale_runtime import T
        parts=[T('Recorded sales for {period}: {amount}.',language,period=result.get('month',''),amount=money(result['sales_inr']))]
        current=result.get('current_period',{})
        if 'sale_count' in current:
            parts.append(T('{count} sale entries across {customers} customer names.',language,count=current['sale_count'],customers=current['customer_count']))
        if 'paid_status_sales_inr' in current:
            parts.append(T('Sales marked paid: {paid}; sales marked unpaid: {unpaid}. These statuses are not a complete cash-flow statement.',language,paid=money(current['paid_status_sales_inr']),unpaid=money(current['unpaid_status_sales_inr'])))
        previous=result.get('comparison_period',{})
        if previous.get('sale_count'):
            parts.append(T('Comparison-period recorded sales: {amount}, from {start} to before {end}.',language,amount=money(previous['sales_inr']),start=previous['start'],end=previous['end_exclusive']))
        top=current.get('top_customer')
        if top:parts.append(T('Largest recorded customer: {name}, sales {amount}.',language,name=top['name'],amount=money(top['sales_inr'])))
        parts.append(T('Record completeness is unverified. Check missing entries and collections before treating this as a trend or available cash.',language))
        return (' '.join(parts),language)
    if intent == 'monthly_expenses' and 'expenses_inr' in result:
        total = money(result['expenses_inr']); period = result.get('month','')
        if language == 'hi': return f"{period} में दर्ज खरीद और खर्च {total} हैं।", 'hi'
        return f"{period} ಅವಧಿಯಲ್ಲಿ ದಾಖಲಾದ ಖರೀದಿ ಮತ್ತು ವೆಚ್ಚಗಳು {total}.", 'kn'
    if intent == 'outstanding_dues' and 'customer_dues_inr' in result:
        total = money(result['customer_dues_inr'])
        if language == 'hi': return f"दर्ज ग्राहक बकाया का अनुमान {total} है। भुगतान के रिकॉर्ड जाँचें।", 'hi'
        return f"ದಾಖಲಾದ ಗ್ರಾಹಕರ ಬಾಕಿಯ ಅಂದಾಜು {total}. ಪಾವತಿ ದಾಖಲೆಗಳನ್ನು ಪರಿಶೀಲಿಸಿ.", 'kn'
    if intent == 'cash_flow_summary' and all(k in result for k in ('inflows_inr','outflows_inr','net_inr')):
        a,b,c = (money(result[k]) for k in ('inflows_inr','outflows_inr','net_inr'))
        if language == 'hi': return f"{result.get('month','')} में दर्ज आवक {a}, जावक {b} और शुद्ध प्रवाह {c} है।", 'hi'
        return f"{result.get('month','')} ಅವಧಿಯಲ್ಲಿ ದಾಖಲಾದ ಒಳಹರಿವು {a}, ಹೊರಹರಿವು {b}, ನಿವ್ವಳ ಹರಿವು {c}.", 'kn'
    if intent == 'receivables_top' and isinstance(result.get('customers'), list):
        rows = result['customers']
        if rows:
            values = '; '.join(f"{row['customer']}: {money(row['outstanding_balance'])}" for row in rows)
            return ((f"दर्ज ग्राहक बकाया: {values}। रिकॉर्ड जाँचें।" if language == 'hi' else f"ದಾಖಲಾದ ಗ್ರಾಹಕರ ಬಾಕಿ: {values}. ದಾಖಲೆಗಳನ್ನು ಪರಿಶೀಲಿಸಿ."), language)
        return (('दर्ज रिकॉर्ड में कोई ग्राहक बकाया नहीं मिला।' if language == 'hi' else 'ದಾಖಲೆಗಳಲ್ಲಿ ಯಾವುದೇ ಗ್ರಾಹಕರ ಬಾಕಿ ಕಂಡುಬಂದಿಲ್ಲ.'), language)
    if intent == 'gstr2b_reconciliation_status' and 'unmatched_invoices' in result:
        count = int(result['unmatched_invoices'])
        return ((f"पिछली ऑफ़लाइन तुलना में {count} चालान मेल नहीं खाए। यह केवल समीक्षा है।" if language == 'hi' else f"ಕೊನೆಯ ಆಫ್‌ಲೈನ್ ಹೋಲಿಕೆಯಲ್ಲಿ {count} ಇನ್‌ವಾಯ್ಸ್‌ಗಳು ಹೊಂದಿಕೆಯಾಗಿಲ್ಲ. ಇದು ಪರಿಶೀಲನೆ ಮಾತ್ರ."), language)
    if intent == 'daily_briefing' and isinstance(result.get('alerts'), list):
        from services.locale_runtime import translated_alert
        alerts=[translated_alert(a,language) for a in result['alerts']]
        if alerts: return ('\n\n'.join(a['what']+' '+a['why']+' '+a['next_action'] for a in alerts),language)
        return (('0 प्राथमिक सूचनाएँ मिलीं।' if language=='hi' else '0 ಆದ್ಯತೆಯ ಸೂಚನೆಗಳು ಕಂಡುಬಂದಿವೆ.'),language)
    if intent == 'receivables_reminder' and 'customer' in result and 'outstanding_balance' in result:
        customer, amount = result['customer'], money(result['outstanding_balance'])
        return ((f"{customer} के लिए अनुस्मारक का मसौदा तैयार है। दर्ज बकाया {amount} है। भेजने से पहले जाँचें।" if language == 'hi' else f"{customer} ಅವರಿಗೆ ಜ್ಞಾಪನೆಯ ಕರಡು ಸಿದ್ಧವಾಗಿದೆ. ದಾಖಲಾದ ಬಾಕಿ {amount}. ಕಳುಹಿಸುವ ಮೊದಲು ಪರಿಶೀಲಿಸಿ."), language)
    from services.locale_runtime import T, catalog
    if result.get('message') in catalog(): return T(result['message'],language),language
    return (('इस प्रश्न के लिए अनुवादित वित्तीय सारांश उपलब्ध नहीं है। नीचे स्रोत परिणाम जाँचें।' if language == 'hi' else 'ಈ ಪ್ರಶ್ನೆಗೆ ಅನುವಾದಿತ ಹಣಕಾಸಿನ ಸಾರಾಂಶ ಲಭ್ಯವಿಲ್ಲ. ಕೆಳಗಿನ ಮೂಲ ಫಲಿತಾಂಶವನ್ನು ಪರಿಶೀಲಿಸಿ.'), language)


def readback(record, language):
    types={'sale':('बिक्री','ಮಾರಾಟ'),'purchase':('खरीद','ಖರೀದಿ'),'expense':('खर्च','ವೆಚ್ಚ'),'customer_payment':('ग्राहक भुगतान','ಗ್ರಾಹಕರ ಪಾವತಿ'),'supplier_payment':('आपूर्तिकर्ता भुगतान','ಪೂರೈಕೆದಾರರ ಪಾವತಿ')}
    modes={'cash':('नकद','ನಗದು'),'upi':('UPI','UPI'),'bank':('बैंक','ಬ್ಯಾಂಕ್'),'credit':('उधार','ಸಾಲ')}
    if language not in ('hi','kn'):
        return f"Please confirm: {record['type']} with {record['party']} for {money(record['amount'])}, {record['payment_mode']}, on {record['date']}."
    i=0 if language=='hi' else 1
    kind=types.get(record['type'],(record['type'],record['type']))[i]
    mode=modes.get(record['payment_mode'],(record['payment_mode'],record['payment_mode']))[i]
    if language=='hi': return f"कृपया पुष्टि करें: {record['party']} के साथ {kind}, राशि {money(record['amount'])}, भुगतान {mode}, तारीख {record['date']}।"
    return f"ದಯವಿಟ್ಟು ದೃಢೀಕರಿಸಿ: {record['party']} ಜೊತೆ {kind}, ಮೊತ್ತ {money(record['amount'])}, ಪಾವತಿ {mode}, ದಿನಾಂಕ {record['date']}।"

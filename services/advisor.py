"""Bounded, deterministic conversation over the allowlisted advisor tools."""
import re
from datetime import date
from services import advisor_tools

COPY = {
 'en': {'cash':'What is your current available cash in rupees?', 'commitments':'How much is committed to upcoming payments in rupees?', 'reserve':'How much cash do you want to keep as a reserve?', 'purchase':'What is the purchase price in rupees?', 'price':'What is the regular selling price per unit?', 'cost':'What is the cost per unit?', 'discount_percent':'What discount percentage are you considering?', 'opening_cash':'What is your opening cash balance?', 'inflows':'What inflows do you expect during the period?', 'outflows':'What outflows do you expect during the period?', 'delayed_receipts':'How much of the expected inflow might be delayed?', 'invalid':'Please provide a non-negative number in rupees or a percentage as requested.', 'unsupported':'I cannot reliably answer that yet. Ask about customer dues, a selected month, affordability, unit margin, or delayed payments.', 'payment':'Which customer and outstanding sale do you mean? Review the customer balance in Receivables, then use the existing transaction review and confirmation flow to record a payment.', 'profit':'A reliable profit calculation needs inventory and cost-of-goods-sold information. Purchases are not automatically cost of goods sold. Please supply those records or consult your accountant.', 'scenario':'Scenario results use your assumptions and are not guarantees.', 'dues':'Recorded customer balances, after recorded payments:', 'period':'Recorded figures for the selected period:', 'empty':'No transactions are recorded for this period. This does not prove there was no activity.', 'sources':'Evidence', 'limit':'Limitations'},
 'hi': {'cash':'अभी उपलब्ध नकद राशि कितनी है?', 'commitments':'आने वाले भुगतानों के लिए कितनी राशि तय है?', 'reserve':'आप कितनी नकद राशि सुरक्षित रखना चाहते हैं?', 'purchase':'खरीद की कीमत कितनी है?', 'price':'प्रति इकाई सामान्य बिक्री मूल्य कितना है?', 'cost':'प्रति इकाई लागत कितनी है?', 'discount_percent':'आप कितने प्रतिशत छूट देना चाहते हैं?', 'opening_cash':'शुरुआती नकद राशि कितनी है?', 'inflows':'इस अवधि में कितनी आवक अपेक्षित है?', 'outflows':'इस अवधि में कितनी जावक अपेक्षित है?', 'delayed_receipts':'अपेक्षित आवक में से कितनी राशि देर से मिल सकती है?', 'invalid':'कृपया माँगी गई राशि या प्रतिशत के लिए शून्य या उससे बड़ी संख्या दें।', 'unsupported':'अभी मैं इसका विश्वसनीय उत्तर नहीं दे सकता। ग्राहक बकाया, चुने हुए महीने, खरीद क्षमता, इकाई मार्जिन या देरी से भुगतान के बारे में पूछें।', 'payment':'कौन सा ग्राहक और बकाया बिक्री है? ग्राहक बकाया देखें, फिर भुगतान दर्ज करने के लिए मौजूदा समीक्षा और पुष्टि प्रक्रिया उपयोग करें।', 'profit':'विश्वसनीय लाभ निकालने के लिए माल और बेचे गए माल की लागत की जानकारी चाहिए। खरीद को अपने आप बेचे गए माल की लागत नहीं मान सकते।', 'scenario':'यह परिदृश्य आपके अनुमानों पर आधारित है; परिणाम की गारंटी नहीं है।', 'dues':'दर्ज भुगतान घटाने के बाद ग्राहक बकाया:', 'period':'चुनी गई अवधि के दर्ज आँकड़े:', 'empty':'इस अवधि में कोई लेनदेन दर्ज नहीं है। इससे गतिविधि न होने की पुष्टि नहीं होती।', 'sources':'साक्ष्य', 'limit':'सीमाएँ'},
 'kn': {'cash':'ಈಗ ಲಭ್ಯವಿರುವ ನಗದು ಎಷ್ಟು?', 'commitments':'ಮುಂಬರುವ ಪಾವತಿಗಳಿಗೆ ಎಷ್ಟು ಹಣ ಮೀಸಲಾಗಿದೆ?', 'reserve':'ನೀವು ಎಷ್ಟು ನಗದನ್ನು ಮೀಸಲಿಡಲು ಬಯಸುತ್ತೀರಿ?', 'purchase':'ಖರೀದಿ ಬೆಲೆ ಎಷ್ಟು?', 'price':'ಪ್ರತಿ ಘಟಕದ ಸಾಮಾನ್ಯ ಮಾರಾಟ ಬೆಲೆ ಎಷ್ಟು?', 'cost':'ಪ್ರತಿ ಘಟಕದ ವೆಚ್ಚ ಎಷ್ಟು?', 'discount_percent':'ನೀವು ಎಷ್ಟು ಶೇಕಡಾ ರಿಯಾಯಿತಿ ನೀಡಲು ಬಯಸುತ್ತೀರಿ?', 'opening_cash':'ಆರಂಭಿಕ ನಗದು ಎಷ್ಟು?', 'inflows':'ಈ ಅವಧಿಯಲ್ಲಿ ಎಷ್ಟು ಒಳಹರಿವು ನಿರೀಕ್ಷಿಸಿದ್ದೀರಿ?', 'outflows':'ಈ ಅವಧಿಯಲ್ಲಿ ಎಷ್ಟು ಹೊರಹರಿವು ನಿರೀಕ್ಷಿಸಿದ್ದೀರಿ?', 'delayed_receipts':'ನಿರೀಕ್ಷಿತ ಒಳಹರಿವಿನಲ್ಲಿ ಎಷ್ಟು ತಡವಾಗಬಹುದು?', 'invalid':'ಕೇಳಿದ ಮೊತ್ತ ಅಥವಾ ಶೇಕಡಾವಾರಿಗೆ ಶೂನ್ಯ ಅಥವಾ ಹೆಚ್ಚಿನ ಸಂಖ್ಯೆಯನ್ನು ನೀಡಿ.', 'unsupported':'ಇದಕ್ಕೆ ಈಗ ವಿಶ್ವಾಸಾರ್ಹ ಉತ್ತರ ನೀಡಲಾಗುವುದಿಲ್ಲ. ಗ್ರಾಹಕರ ಬಾಕಿ, ಆಯ್ದ ತಿಂಗಳು, ಖರೀದಿ ಸಾಮರ್ಥ್ಯ, ಘಟಕದ ಲಾಭಾಂಶ ಅಥವಾ ತಡ ಪಾವತಿ ಬಗ್ಗೆ ಕೇಳಿ.', 'payment':'ಯಾವ ಗ್ರಾಹಕ ಮತ್ತು ಬಾಕಿ ಮಾರಾಟವನ್ನು ಉದ್ದೇಶಿಸಿದ್ದೀರಿ? ಗ್ರಾಹಕರ ಬಾಕಿ ಪರಿಶೀಲಿಸಿ, ನಂತರ ಪಾವತಿ ದಾಖಲಿಸಲು ಇರುವ ಪರಿಶೀಲನೆ ಮತ್ತು ದೃಢೀಕರಣ ವಿಧಾನ ಬಳಸಿ.', 'profit':'ವಿಶ್ವಾಸಾರ್ಹ ಲಾಭ ಲೆಕ್ಕಕ್ಕೆ ದಾಸ್ತಾನು ಮತ್ತು ಮಾರಾಟವಾದ ಸರಕುಗಳ ವೆಚ್ಚ ಬೇಕು. ಖರೀದಿಯನ್ನು ಸ್ವಯಂಚಾಲಿತವಾಗಿ ಮಾರಾಟವಾದ ಸರಕುಗಳ ವೆಚ್ಚವೆಂದು ಪರಿಗಣಿಸಲಾಗುವುದಿಲ್ಲ.', 'scenario':'ಈ ಸನ್ನಿವೇಶವು ನಿಮ್ಮ ಊಹೆಗಳ ಮೇಲೆ ಆಧಾರಿತವಾಗಿದೆ; ಫಲಿತಾಂಶಕ್ಕೆ ಖಾತರಿ ಇಲ್ಲ.', 'dues':'ದಾಖಲಾದ ಪಾವತಿಗಳನ್ನು ಕಡಿತಗೊಳಿಸಿದ ನಂತರ ಗ್ರಾಹಕರ ಬಾಕಿ:', 'period':'ಆಯ್ದ ಅವಧಿಯ ದಾಖಲಾದ ಅಂಕಿಅಂಶಗಳು:', 'empty':'ಈ ಅವಧಿಯಲ್ಲಿ ಯಾವುದೇ ವಹಿವಾಟು ದಾಖಲಾಗಿಲ್ಲ. ಇದರಿಂದ ಚಟುವಟಿಕೆ ಇರಲಿಲ್ಲ ಎಂದು ಸಾಬೀತಾಗುವುದಿಲ್ಲ.', 'sources':'ಪುರಾವೆ', 'limit':'ಮಿತಿಗಳು'}
}
SCENARIOS = {'affordability': ('cash','commitments','reserve','purchase'), 'unit_margin': ('price','cost','discount_percent'), 'delayed_payment': ('opening_cash','inflows','outflows','delayed_receipts')}
COMPARE_COPY = {
 'en': ('Selected month versus previous calendar month:', 'Which two periods should I compare? Choose a reporting month and ask to compare it with the previous month.'),
 'hi': ('चुना हुआ महीना और पिछला कैलेंडर महीना:', 'किन दो अवधियों की तुलना करूँ? रिपोर्ट का महीना चुनें और पिछले महीने से तुलना पूछें।'),
 'kn': ('ಆಯ್ದ ತಿಂಗಳು ಮತ್ತು ಹಿಂದಿನ ಕ್ಯಾಲೆಂಡರ್ ತಿಂಗಳು:', 'ಯಾವ ಎರಡು ಅವಧಿಗಳನ್ನು ಹೋಲಿಸಬೇಕು? ವರದಿ ತಿಂಗಳನ್ನು ಆಯ್ಕೆ ಮಾಡಿ ಹಿಂದಿನ ತಿಂಗಳೊಂದಿಗೆ ಹೋಲಿಕೆ ಕೇಳಿ.')}
NEXT_STEP = {
 'en': 'Next: check the assumptions and upcoming obligations before deciding.',
 'hi': 'अगला कदम: निर्णय लेने से पहले मान्यताएँ और आने वाले भुगतान जाँचें।',
 'kn': 'ಮುಂದಿನ ಹಂತ: ನಿರ್ಧಾರಕ್ಕೂ ಮೊದಲು ಊಹೆಗಳು ಮತ್ತು ಮುಂಬರುವ ಪಾವತಿಗಳನ್ನು ಪರಿಶೀಲಿಸಿ.'}
RECORD_LIMIT = {
 'en': 'Only recorded transactions are included; missing records or payments may change the result.',
 'hi': 'केवल दर्ज लेनदेन शामिल हैं; छूटे रिकॉर्ड या भुगतान से परिणाम बदल सकता है।',
 'kn': 'ದಾಖಲಾದ ವಹಿವಾಟುಗಳು ಮಾತ್ರ ಸೇರಿವೆ; ಕಾಣೆಯಾದ ದಾಖಲೆಗಳು ಅಥವಾ ಪಾವತಿಗಳಿಂದ ಫಲಿತಾಂಶ ಬದಲಾಗಬಹುದು.'}
PERIOD_LIMIT = {
 'en': 'Cash movement is not the cash balance. Sales are not receipts; purchases are not automatically cost of goods sold.',
 'hi': 'नकद प्रवाह नकद शेष नहीं है। बिक्री प्राप्ति नहीं है; खरीद अपने आप बेचे गए माल की लागत नहीं है।',
 'kn': 'ನಗದು ಚಲನೆ ನಗದು ಶಿಲ್ಕಲ್ಲ. ಮಾರಾಟ ಸ್ವೀಕೃತಿಯಲ್ಲ; ಖರೀದಿ ಸ್ವಯಂಚಾಲಿತವಾಗಿ ಮಾರಾಟವಾದ ಸರಕುಗಳ ವೆಚ್ಚವಲ್ಲ.'}
AFFORDABILITY_RESULT={
 'en': ('On these inputs, the purchase fits within your chosen reserve.', 'On these inputs, the purchase would use money needed for your chosen reserve.'),
 'hi': ('इन मानों पर खरीद के बाद चुनी गई सुरक्षित राशि बनी रहेगी।', 'इन मानों पर खरीद से चुनी गई सुरक्षित राशि में कमी आएगी।'),
 'kn': ('ಈ ಮೊತ್ತಗಳ ಪ್ರಕಾರ ಖರೀದಿಯ ನಂತರ ಆಯ್ದ ಮೀಸಲು ಉಳಿಯುತ್ತದೆ.', 'ಈ ಮೊತ್ತಗಳ ಪ್ರಕಾರ ಖರೀದಿಯಿಂದ ಆಯ್ದ ಮೀಸಲು ಕಡಿಮೆಯಾಗುತ್ತದೆ.')}
PAYMENT_COPY={
 'en':{'customer':'Which customer made the payment? Use the exact customer name shown in the ledger. Saving requires confirmation.', 'selected_invoice':'Which sale transaction ID should receive the payment? Open recorded sales are listed below.', 'payment_amount':'What is the proposed payment amount?', 'receipt_allocations':'Earlier receipts are not linked to specific sales in the ledger. Review their allocations before choosing an outstanding sale.', 'excess_payment_allocation':'The payment exceeds this sale balance. How should the excess be handled? No payment has been saved.', 'done':'This is a preview only. Review the payment in the existing transaction confirmation flow before saving.', 'invalid':'Select an existing open sale for this customer and enter a positive amount.', 'none':'No recorded open sales were found. Missing records do not prove there is no balance.'},
 'hi':{'customer':'भुगतान किस ग्राहक ने किया? लेजर में दिया सटीक नाम लिखें।','selected_invoice':'भुगतान किस बिक्री लेनदेन ID पर लगाना है? दर्ज बकाया बिक्री नीचे हैं।','payment_amount':'प्रस्तावित भुगतान राशि कितनी है?','receipt_allocations':'पुराने भुगतान लेजर में किसी बिक्री से जुड़े नहीं हैं। बकाया चुनने से पहले उनका आवंटन जाँचें।','excess_payment_allocation':'भुगतान इस बिक्री के बकाये से अधिक है। अतिरिक्त राशि का क्या करना है? कोई भुगतान सहेजा नहीं गया।','done':'यह केवल पूर्वावलोकन है। सहेजने से पहले मौजूदा लेनदेन पुष्टि प्रक्रिया में भुगतान जाँचें।','invalid':'इस ग्राहक की दर्ज बकाया बिक्री चुनें और सकारात्मक राशि दें।','none':'कोई बकाया बिक्री दर्ज नहीं मिली। रिकॉर्ड न होने से बकाया शून्य सिद्ध नहीं होता।'},
 'kn':{'customer':'ಪಾವತಿ ಮಾಡಿದ ಗ್ರಾಹಕರು ಯಾರು? ಲೆಡ್ಜರ್‌ನಲ್ಲಿರುವ ನಿಖರ ಹೆಸರನ್ನು ನೀಡಿ.','selected_invoice':'ಪಾವತಿಯನ್ನು ಯಾವ ಮಾರಾಟ ವಹಿವಾಟಿನ ID ಗೆ ಅನ್ವಯಿಸಬೇಕು? ದಾಖಲಾದ ಬಾಕಿ ಮಾರಾಟಗಳನ್ನು ಕೆಳಗೆ ತೋರಿಸಲಾಗಿದೆ.','payment_amount':'ಪ್ರಸ್ತಾಪಿತ ಪಾವತಿ ಮೊತ್ತ ಎಷ್ಟು?','receipt_allocations':'ಹಿಂದಿನ ಪಾವತಿಗಳು ಲೆಡ್ಜರ್‌ನಲ್ಲಿ ನಿರ್ದಿಷ್ಟ ಮಾರಾಟಕ್ಕೆ ಜೋಡಿಸಲಾಗಿಲ್ಲ. ಬಾಕಿ ಆಯ್ಕೆ ಮಾಡುವ ಮೊದಲು ಹಂಚಿಕೆಯನ್ನು ಪರಿಶೀಲಿಸಿ.','excess_payment_allocation':'ಪಾವತಿ ಈ ಮಾರಾಟದ ಬಾಕಿಗಿಂತ ಹೆಚ್ಚಾಗಿದೆ. ಹೆಚ್ಚುವರಿ ಮೊತ್ತವನ್ನು ಹೇಗೆ ನಿರ್ವಹಿಸಬೇಕು? ಪಾವತಿ ಉಳಿಸಲಾಗಿಲ್ಲ.','done':'ಇದು ಮುನ್ನೋಟ ಮಾತ್ರ. ಉಳಿಸುವ ಮೊದಲು ಇರುವ ವಹಿವಾಟಿನ ದೃಢೀಕರಣ ವಿಧಾನದಲ್ಲಿ ಪರಿಶೀಲಿಸಿ.','invalid':'ಈ ಗ್ರಾಹಕರ ದಾಖಲಾದ ಬಾಕಿ ಮಾರಾಟವನ್ನು ಆಯ್ಕೆ ಮಾಡಿ ಮತ್ತು ಧನಾತ್ಮಕ ಮೊತ್ತ ನೀಡಿ.','none':'ದಾಖಲಾದ ಬಾಕಿ ಮಾರಾಟಗಳು ಕಂಡುಬಂದಿಲ್ಲ. ದಾಖಲೆ ಇಲ್ಲದಿರುವುದು ಬಾಕಿ ಶೂನ್ಯವೆಂದು ಸಾಬೀತುಪಡಿಸುವುದಿಲ್ಲ.'}}
ALIASES = {'cash': r'\bcash\b|नकद|ನಗದು', 'commitments': r'\b(?:commitments?|bills?|obligations?)\b|भुगतान|ಪಾವತಿ', 'reserve': r'\breserve\b|सुरक्षित|म reserve|ಮೀಸಲು', 'purchase': r'\b(?:purchase|price|cost)\b|खरीद|कीमत|ಖರೀದಿ|ಬೆಲೆ', 'price': r'\b(?:price|selling)\b|बिक्री मूल्य|ಮಾರಾಟ ಬೆಲೆ', 'cost': r'\bcost\b|लागत|ವೆಚ್ಚ', 'discount_percent': r'\bdiscount\b|छूट|ರಿಯಾಯಿತಿ', 'opening_cash': r'\bopening\b|शुरुआती|ಆರಂಭಿಕ', 'inflows': r'\binflows?\b|आवक|ಒಳಹರಿವು', 'outflows': r'\boutflows?\b|जावक|ಹೊರಹರಿವು', 'delayed_receipts': r'\b(?:delay|delayed)\b|देरी|तड|ತಡ'}


def _scenario(text):
    t = text.casefold()
    if re.search(r'\b(?:discount|margin)\b|छूट|मार्जिन|ರಿಯಾಯಿತಿ|ಲಾಭಾಂಶ', t): return 'unit_margin'
    if re.search(r'\b(?:late|delay|delayed)\b|देरी|देर से|ತಡ', t) and re.search(r'\b(?:payment|receipt|cash)\b|भुगतान|नकद|ಪಾವತಿ|ನಗದು', t): return 'delayed_payment'
    if re.search(r'\b(?:afford|affordable|can i buy)\b|खरीद सक(?:ता|ती|ते)|खरीद पाऊ|ಖರೀದಿಸಬಹುದ|ಸಾಧ್ಯವ', t): return 'affordability'
    return None


def _number(text):
    matches = re.findall(r'(?<![\w.])-?\d[\d,]*(?:\.\d+)?', text)
    if len(matches) > 1 and not re.search(r'\b(?:actually|correction|instead)\b|सुधार|वास्तव में|ತಿದ್ದುಪಡಿ', text, re.I):
        return None
    return matches[-1].replace(',', '') if matches else None


def _render_fact(key, value, lang):
    labels = {
      'available_after_commitments_and_reserve':('Available after commitments and reserve','देय राशि और सुरक्षित नकद के बाद उपलब्ध','ಪಾವತಿ ಮತ್ತು ಮೀಸಲು ನಂತರ ಲಭ್ಯ'),
      'after_purchase':('Cash after purchase','खरीद के बाद नकद','ಖರೀದಿ ನಂತರ ನಗದು'),
      'discounted_price':('Discounted unit price','छूट के बाद प्रति इकाई मूल्य','ರಿಯಾಯಿತಿ ನಂತರ ಘಟಕದ ಬೆಲೆ'),
      'unit_margin':('Unit margin','प्रति इकाई मार्जिन','ಘಟಕದ ಲಾಭಾಂಶ'),
      'baseline_closing_cash':('Baseline closing cash','सामान्य अनुमान में अंतिम नकद','ಮೂಲ ಅಂದಾಜಿನ ಕೊನೆಯ ನಗದು'),
      'closing_cash_with_delayed_receipts':('Cash with delayed receipts','देरी से भुगतान पर अंतिम नकद','ತಡ ಪಾವತಿಯೊಂದಿಗೆ ಕೊನೆಯ ನಗದು')}
    labels.update({'sales':('Recorded sales','दर्ज बिक्री','ದಾಖಲಾದ ಮಾರಾಟ'),
      'customer_receipts':('Customer payments received','प्राप्त ग्राहक भुगतान','ಸ್ವೀಕರಿಸಿದ ಗ್ರಾಹಕ ಪಾವತಿಗಳು'),
      'cash_inflows':('Recorded cash inflows','दर्ज नकद आवक','ದಾಖಲಾದ ನಗದು ಒಳಹರಿವು'),
      'purchases':('Recorded purchases','दर्ज खरीद','ದಾಖಲಾದ ಖರೀದಿ'),
      'expenses':('Recorded expenses','दर्ज खर्च','ದಾಖಲಾದ ವೆಚ್ಚಗಳು'),
      'cash_outflows':('Recorded cash outflows','दर्ज नकद जावक','ದಾಖಲಾದ ನಗದು ಹೊರಹರಿವು'),
      'net_cash_movement':('Recorded net cash movement','दर्ज शुद्ध नकद प्रवाह','ದಾಖಲಾದ ನಿವ್ವಳ ನಗದು ಚಲನೆ')})
    label=labels.get(key,(key.replace('_',' '),)*3)[{'en':0,'hi':1,'kn':2}.get(lang,0)]
    return f'{label}: ₹{value}'


def respond(state, text, month, lang='en'):
    """Return a new state and structured response; never execute a model command."""
    lang = lang if lang in COPY else 'en'; copy = COPY[lang]
    state = {'messages': list(state.get('messages', [])), 'scenario': state.get('scenario'), 'inputs': dict(state.get('inputs', {})), 'waiting': state.get('waiting'), 'last_input': state.get('last_input'), 'pending_period':state.get('pending_period',False), 'payment_review':state.get('payment_review'), 'retail_flow':state.get('retail_flow'), 'dues_allocations':list(state.get('dues_allocations',[]))}
    text = str(text).strip()[:4000]
    if not text: raise ValueError('Enter a question')
    state['messages'].append({'role':'user','text':text})
    lower = text.casefold(); requested = _scenario(text)
    if lower.strip() in ('clear allocations','clear receipt allocations','आवंटन हटाएँ','आवंटन हटाएं','ಹಂಚಿಕೆಗಳನ್ನು ತೆರವುಗೊಳಿಸಿ'):
        state.update(dues_allocations=[],retail_flow=None,payment_review=None)
        response={'text':{'en':'Saved conversation assumptions about receipt allocations were cleared; no ledger record was changed.','hi':'बातचीत के भुगतान आवंटन संबंधी अनुमान हटाए गए; लेजर नहीं बदला।','kn':'ಸಂವಾದದ ಪಾವತಿ ಹಂಚಿಕೆ ಊಹೆಗಳನ್ನು ತೆರವುಗೊಳಿಸಲಾಗಿದೆ; ಲೆಡ್ಜರ್ ಬದಲಾಗಿಲ್ಲ.'}[lang],'facts':None}
        state['messages'].append({'role':'assistant','text':response['text'],'facts':None,'language':lang})
        return state,response
    if lower.strip() in ('cancel','start over','cancel review','रद्द','रद्द करें','रद्द करो','ರದ್ದು','ರದ್ದುಮಾಡಿ'):
        state.update(payment_review=None,retail_flow=None,scenario=None,inputs={},waiting=None,last_input=None,pending_period=False)
        response={'text':{'en':'Review cancelled. No transaction was saved.','hi':'समीक्षा रद्द की गई। कोई लेनदेन नहीं सहेजा गया।','kn':'ಪರಿಶೀಲನೆ ರದ್ದಾಗಿದೆ. ಯಾವುದೇ ವಹಿವಾಟನ್ನು ಉಳಿಸಲಾಗಿಲ್ಲ.'}[lang],'facts':None}
        state['messages'].append({'role':'assistant','text':response['text'],'facts':None,'language':lang})
        return state,response
    payment_request=bool(re.search(r'\b(?:record|add|save|apply|allocate|received)\b.*\b(?:payment|receipt|invoice|bill)\b|\b(?:payment|receipt)\b.*\b(?:invoice|bill|sale)\b|भुगतान.*(?:दर्ज|बिल|चालान)|ಪಾವತಿ.*(?:ದಾಖಲ|ಇನ್‌ವಾಯ್ಸ್|ಬಿಲ್)',lower))
    if re.search(r'\b(?:supplier|vendor)\b|आपूर्तिकर्ता|ಪೂರೈಕೆದಾರ',lower):
        payment_request=False
        if re.search(r'\b(?:due|overdue|bill|payment)\b|बकाय|भुगतान|ಬಾಕಿ|ಪಾವತಿ',lower):requested=None
    if payment_request and not state['payment_review']:
        state.update(payment_review={'customer':None,'payment_amount':None,'selected_invoice_id':None,'waiting':None},scenario=None,inputs={},waiting=None,retail_flow=None)
    if state['payment_review']:
        flow=state['payment_review']; paycopy=PAYMENT_COPY[lang]
        rows=advisor_tools._rows(); customers={str(r['party']) for r in rows if r['type']=='sale' and r['status']=='unpaid'}
        matched=[name for name in customers if name.casefold() in lower]
        if len(matched)==1:flow['customer']=matched[0]
        elif flow['waiting']=='customer':
            exact=[name for name in customers if name.casefold()==lower.strip()]
            if len(exact)==1:flow['customer']=exact[0]
        n=_number(text)
        if n:
            if flow['waiting']=='selected_invoice' or re.search(r'\b(?:id|invoice|sale)\s*#?\s*\d+',lower):flow['selected_invoice_id']=n
            elif flow['waiting'] in ('payment_amount','excess_payment_allocation') or (payment_request and not re.search(r'\b(?:id|invoice|sale)\s*#?\s*\d+',lower)):flow['payment_amount']=n
        try:
            facts=advisor_tools.run('read_only_allocation',{'customer':flow['customer'],'payment_amount':flow['payment_amount'],'selected_invoice_id':flow['selected_invoice_id'],'allocations':state['dues_allocations']})
            missing=facts.get('missing_field');flow['waiting']=missing
            lines=[f"#{i['transaction_id']} · {i['customer']} · "+(f"₹{i['outstanding_inr']}" if i['outstanding_inr'] is not None else {'en':'balance unknown','hi':'बकाया अज्ञात','kn':'ಬಾಕಿ ತಿಳಿದಿಲ್ಲ'}[lang]) for i in facts.get('open_invoices',[])]
            if facts.get('open_invoices_truncated'):lines.append({'en':'Only the first 250 recorded sales are shown.','hi':'केवल पहली 250 दर्ज बिक्री दिखाई गई हैं।','kn':'ಮೊದಲ 250 ದಾಖಲಾದ ಮಾರಾಟಗಳನ್ನು ಮಾತ್ರ ತೋರಿಸಲಾಗಿದೆ.'}[lang])
            if missing:
                response={'text':paycopy.get(missing,paycopy['invalid'])+('\n'+'\n'.join(lines) if lines else ''),'facts':facts}
            else:
                m=facts['metrics'];response={'text':f"#{m['selected_invoice']} · ₹{m['outstanding_before_inr']} → ₹{m['outstanding_after_inr']}\n"+paycopy['done'],'facts':facts}
                state['payment_review']=None
        except ValueError:
            flow['selected_invoice_id']=None
            response={'text':paycopy['invalid'],'facts':None}
        state['messages'].append({'role':'assistant','text':response['text'],'facts':response['facts'],'language':lang})
        state['messages']=state['messages'][-80:]
        return state,response
    from services.advisor_retail_conversation import dispatch
    if state['scenario'] and not requested and re.search(r'\b(?:customers?|profit|sales?|expenses?|supplier|vendor|runway|duplicate|twice)\b|ग्राहक|बिक्री|मुनाफ|आपूर्तिकर्ता|ग्रಾಹಕ|ಮಾರಾಟ|ಪೂರೈಕೆದಾರ|ನಕಲು',lower):
        scenario_fields=SCENARIOS[state['scenario']]
        if not (_number(text) and any(re.search(ALIASES[field],lower) for field in scenario_fields)):
            state.update(scenario=None,inputs={},waiting=None,last_input=None)
    if requested and state.get('retail_flow'):
        state['retail_flow']=None
    if state.get('scenario') is None and not requested:
        response=dispatch(state,text,month,lang)
        if response is not None:
            state['messages'].append({'role':'assistant','text':response['text'],'facts':response['facts'],'language':lang})
            state['messages']=state['messages'][-80:]
            return state,response
    if requested and requested != state['scenario']:
        state.update(scenario=requested, inputs={}, waiting=None, last_input=None)
    elif not requested and state['scenario'] and re.search(r'\b(?:customers?|profit|sales|expenses?)\b|ग्राहक|बिक्री|मुनाफ|ಗ್ರಾಹಕ|ಮಾರಾಟ', lower):
        state.update(scenario=None, inputs={}, waiting=None, last_input=None)
    if state['scenario']:
        scenario=state['scenario']; fields=SCENARIOS[scenario]; inputs=state['inputs']
        number=_number(text)
        changed=None
        if number:
            matches=[f for f in fields if re.search(ALIASES[f], lower)]
            if len(matches)==1: changed=matches[0]
            elif not matches and state['last_input'] and re.search(r'\b(?:actually|correction|instead)\b|सुधार|वास्तव में|ತಿದ್ದುಪಡಿ',lower): changed=state['last_input']
            elif state['waiting'] and not matches: changed=state['waiting']
            if changed:
                value=advisor_tools.money(number)
                if value < 0: response={'text':copy['invalid'],'facts':None}; state['messages'].append({'role':'assistant','text':response['text']}); return state,response
                inputs[changed]=str(value)
                state['last_input']=changed
        missing=[f for f in fields if f not in inputs]
        if missing:
            state['waiting']=missing[0]; response={'text':copy[missing[0]],'facts':None}
        else:
            state['waiting']=None
            try:
                facts=advisor_tools.run(scenario, inputs)
                conclusion=''
                if scenario=='affordability':
                    conclusion='\n'+AFFORDABILITY_RESULT[lang][0 if advisor_tools.money(facts['facts_rupees']['after_purchase']) >= 0 else 1]
                response={'text':copy['scenario']+'\n'+'\n'.join(_render_fact(k,v,lang) for k,v in facts['facts_rupees'].items())+conclusion+'\n'+NEXT_STEP[lang], 'facts':facts}
            except ValueError:
                response={'text':copy['invalid'],'facts':None}
    elif re.search(r'\b(?:record|add|save)\b.*\bpayment\b|भुगतान.*दर्ज|ಪಾವತಿ.*ದಾಖಲ',lower):
        response={'text':copy['payment'],'facts':advisor_tools.customer_dues()}
    elif re.search(r'\bprofit\b|मुनाफ|लाभ|ಲಾಭ',lower):
        response={'text':copy['profit'],'facts':advisor_tools.completeness()}
    elif re.search(r'\bcustomers?\b|ग्राहक|ಗ್ರಾಹಕ|ಗಿರಾಕಿ',lower) and re.search(r'\b(?:owe|dues?|outstanding|balance)\b|बकाय|बाकी|देना|ಬಾಕಿ|ನೀಡಬೇಕ|ಕೊಡಬೇಕ',lower):
        overdue=bool(re.search(r'\boverdue\b|देर|अतिदेय|ಮಿತಿಮೀರಿದ|ತಡ',lower))
        facts=advisor_tools.customer_dues(sort_by='overdue' if overdue else 'outstanding'); ranking=bool(re.search(r'\b(?:which|who|most|top|largest)\b|कौन|किस|सबसे|ಯಾವ|ಹೆಚ್ಚು',lower))
        if overdue:
            lines=[f"{c['customer']}: ₹{c['overdue_rupees']}" for c in facts['customers'] if advisor_tools.money(c['overdue_rupees'])>0][:3]
        else:
            lines=[f"{c['customer']}: ₹{c['outstanding_rupees']}" for c in facts['customers'][:3]] if ranking else [f"₹{facts['total_rupees']}"]
        response={'text':copy['dues']+'\n'+'\n'.join(lines or ['₹0.00'])+'\n'+RECORD_LIMIT[lang], 'facts':facts}
    elif re.search(r'\b(?:sales|sale|expenses?|cash flow|purchases?)\b|बिक्री|खर्च|खरीद|ಮಾರಾಟ|ವೆಚ್ಚ|ಖರೀದಿ',lower) or (state['pending_period'] and re.search(r'\b(?:last|previous) month\b|पिछले महीने|पिछला महीना|ಹಿಂದಿನ ತಿಂಗಳ',lower)):
        start=date.fromisoformat(month+'-01'); end=(date(start.year+1,1,1) if start.month==12 else date(start.year,start.month+1,1))
        from datetime import timedelta
        if re.search(r'\brecently\b|\b(?:rising|falling|increasing|decreasing)\b|हाल में|बढ़|घट|ಇತ್ತೀಚೆ|ಹೆಚ್ಚಿ|ಕಡಿಮೆ',lower) and not re.search(r'\b(?:last|previous) month\b|पिछले महीने|पिछला महीना|ಹಿಂದಿನ ತಿಂಗಳ',lower):
            state['pending_period']=True
            response={'text':COMPARE_COPY[lang][1],'facts':None}
        elif re.search(r'\b(?:compare|compared|versus|vs)\b|तुलना|होलिक|ಹೋಲಿಕೆ|ಹೋಲಿಸಿ',lower) and not re.search(r'\b(?:last|previous) month\b|पिछले महीने|पिछला महीना|ಹಿಂದಿನ ತಿಂಗಳ',lower):
            state['pending_period']=True
            response={'text':COMPARE_COPY[lang][1],'facts':None}
        elif re.search(r'\b(?:compare|compared|versus|vs|rising|falling|increasing|decreasing)\b|तुलना|होलिक|ಹೋಲಿಕೆ|ಹೋಲಿಸಿ|बढ़|घट|ಹೆಚ್ಚಿ|ಕಡಿಮೆ',lower) or state['pending_period']:
            previous_end=start-timedelta(days=1); previous_start=previous_end.replace(day=1)
            facts=advisor_tools.compare_periods(start.isoformat(),(end-timedelta(days=1)).isoformat(),previous_start.isoformat(),previous_end.isoformat())
            args={'start':start.isoformat(),'end':(end-timedelta(days=1)).isoformat(),'comparison_start':previous_start.isoformat(),'comparison_end':previous_end.isoformat()}
            facts['sales_comparison']=advisor_tools.run('read_only_period_compare',args)
            facts['paid_expenses_comparison']=advisor_tools.run('read_only_expenses',args)
            change_label={'en':'Change','hi':'अंतर','kn':'ಬದಲಾವಣೆ'}[lang]
            lines=[change_label+': '+_render_fact(k,v,lang) for k,v in facts['changes_rupees'].items()]
            labels={'en':('Sales change percentage','Paid expense change percentage','undefined: prior period is zero'),
                    'hi':('बिक्री परिवर्तन प्रतिशत','भुगतान किए खर्च का परिवर्तन प्रतिशत','अपरिभाषित: पिछली अवधि शून्य है'),
                    'kn':('ಮಾರಾಟ ಬದಲಾವಣೆ ಶೇಕಡಾ','ಪಾವತಿಸಿದ ವೆಚ್ಚದ ಬದಲಾವಣೆ ಶೇಕಡಾ','ನಿರ್ಧರಿಸಲಾಗದು: ಹಿಂದಿನ ಅವಧಿ ಶೂನ್ಯವಾಗಿದೆ')}[lang]
            for label,key in zip(labels[:2],('sales_comparison','paid_expenses_comparison')):
                value=facts[key]['metrics']['percentage_change'];lines.append(label+': '+(str(value)+'%' if value is not None else labels[2]))
            response={'text':COMPARE_COPY[lang][0]+' '+month+' / '+previous_start.strftime('%Y-%m')+'\n'+'\n'.join(lines),'facts':facts}
            state['pending_period']=False
        else:
            facts=advisor_tools.period_summary(start.isoformat(),(end-timedelta(days=1)).isoformat())
            response={'text':(copy['period'] if facts['evidence']['transaction_ids'] else copy['empty'])+' '+facts['period']['start']+' – '+facts['period']['end']+'\n'+'\n'.join(_render_fact(k,v,lang) for k,v in facts['facts_rupees'].items()),'facts':facts}
    else: response={'text':copy['unsupported'],'facts':None}
    if response['facts'] and response['facts'].get('tool') in ('period_summary','compare_periods'):
        response['text']+='\n'+RECORD_LIMIT[lang]+' '+PERIOD_LIMIT[lang]
    from services.advisor_references import find_references
    references = find_references(text)
    if references and response['facts'] is not None:
        response['facts']['references'] = references
    state['messages'].append({'role':'assistant','text':response['text'], 'facts':response['facts'], 'language':lang})
    state['messages']=state['messages'][-80:]
    return state,response

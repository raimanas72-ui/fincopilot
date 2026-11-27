"""Local language preferences and reviewed-by-code static UI strings."""
import sqlite3
from datetime import datetime
import database

NAMES = {'en':'English','hi':'Hindi','kn':'Kannada'}
CODES = {v:k for k,v in NAMES.items()}

def code(value):
    return value if value in NAMES else CODES.get(value,'en')

def migrate():
    with database.connection() as db:
        if db.execute('SELECT 1 FROM auth_schema_versions WHERE version=3').fetchone():
            return
        backup = database.DB_PATH.with_name(database.DB_PATH.stem + '_before_language_' + datetime.now().strftime('%Y%m%d_%H%M%S_%f') + '.db')
        target=sqlite3.connect(backup)
        try: db.backup(target)
        finally: target.close()
        db.execute('BEGIN IMMEDIATE')
        columns={r['name'] for r in db.execute('PRAGMA table_info(accounts)')}
        if 'language_code' not in columns:
            db.execute("ALTER TABLE accounts ADD COLUMN language_code TEXT NOT NULL DEFAULT 'en' CHECK(language_code IN ('en','hi','kn'))")
        db.execute("UPDATE accounts SET language_code=CASE language WHEN 'Hindi' THEN 'hi' WHEN 'Kannada' THEN 'kn' ELSE 'en' END")
        db.execute('INSERT OR IGNORE INTO auth_schema_versions(version) VALUES(3)')

STRINGS = {
'en': {'Home':'Home','Dashboard':'Dashboard',"Today's Briefing":"Today's Briefing",'Receivables':'Receivables','Transactions':'Transactions','Finance questions':'Finance questions','Voice transaction':'Voice transaction','Cash-flow forecast':'Cash-flow forecast','GSTR-2B review':'GSTR-2B review','GST invoices':'GST invoices','Audit log':'Audit log','Shop settings':'Shop settings','Preferred language':'Preferred language','Save language preference':'Save language preference','Log out':'Log out','Your business at a glance':'Your business at a glance','Total sales':'Total sales','Purchases + expenses':'Purchases + expenses','Estimated profit':'Estimated profit','Customer dues':'Customer dues','Selected month':'Selected month'},
'hi': {'Home':'मुखपृष्ठ','Dashboard':'डैशबोर्ड',"Today's Briefing":'आज का सार','Receivables':'ग्राहक बकाया','Transactions':'लेनदेन','Finance questions':'वित्तीय प्रश्न','Voice transaction':'आवाज़ से लेनदेन','Cash-flow forecast':'नकदी प्रवाह अनुमान','GSTR-2B review':'GSTR-2B समीक्षा','GST invoices':'GST चालान','Audit log':'गतिविधि रिकॉर्ड','Shop settings':'दुकान सेटिंग','Preferred language':'पसंदीदा भाषा','Save language preference':'भाषा सहेजें','Log out':'लॉग आउट','Your business at a glance':'आपके व्यवसाय की एक झलक','Total sales':'कुल बिक्री','Purchases + expenses':'खरीद और खर्च','Estimated profit':'अनुमानित लाभ','Customer dues':'ग्राहक बकाया','Selected month':'चुना गया महीना'},
'kn': {'Home':'ಮುಖಪುಟ','Dashboard':'ಡ್ಯಾಶ್‌ಬೋರ್ಡ್',"Today's Briefing":'ಇಂದಿನ ಸಾರಾಂಶ','Receivables':'ಗ್ರಾಹಕರ ಬಾಕಿ','Transactions':'ವಹಿವಾಟುಗಳು','Finance questions':'ಹಣಕಾಸಿನ ಪ್ರಶ್ನೆಗಳು','Voice transaction':'ಧ್ವನಿ ವಹಿವಾಟು','Cash-flow forecast':'ನಗದು ಹರಿವಿನ ಅಂದಾಜು','GSTR-2B review':'GSTR-2B ಪರಿಶೀಲನೆ','GST invoices':'GST ಇನ್‌ವಾಯ್ಸ್‌ಗಳು','Audit log':'ಚಟುವಟಿಕೆ ದಾಖಲೆ','Shop settings':'ಅಂಗಡಿ ಸೆಟ್ಟಿಂಗ್‌ಗಳು','Preferred language':'ಆದ್ಯತೆಯ ಭಾಷೆ','Save language preference':'ಭಾಷೆ ಉಳಿಸಿ','Log out':'ಲಾಗ್ ಔಟ್','Your business at a glance':'ನಿಮ್ಮ ವ್ಯಾಪಾರದ ಒಂದು ನೋಟ','Total sales':'ಒಟ್ಟು ಮಾರಾಟ','Purchases + expenses':'ಖರೀದಿ ಮತ್ತು ವೆಚ್ಚಗಳು','Estimated profit':'ಅಂದಾಜು ಲಾಭ','Customer dues':'ಗ್ರಾಹಕರ ಬಾಕಿ','Selected month':'ಆಯ್ದ ತಿಂಗಳು'}
}

def tr(key, language):
    return STRINGS.get(code(language), STRINGS['en']).get(key, STRINGS['en'].get(key,key))

PAGE_COPY = {
'en': {},
'hi': {
'Dashboard':('अवलोकन','आपके व्यवसाय की एक झलक','बिक्री, खर्च और ग्राहकों से मिलने वाली राशि समझें।'),
"Today's Briefing":('दैनिक प्राथमिकताएँ','आज का सार','अपने लेजर, नकदी अनुमान और नवीनतम चालान समीक्षा से सूचनाएँ देखें।'),
'Receivables':('ग्राहक संपर्क','ग्राहक बकाया','अवैतनिक राशि देखें और समीक्षा के लिए अनुस्मारक तैयार करें।'),
'Transactions':('लेखा','लेनदेन','लेजर आयात करें, प्रविष्टि जोड़ें और रिकॉर्ड जाँचें।'),
'Finance questions':('FinCopilot से पूछें','अपने पैसे के बारे में पूछें','सवाल लिखें या बोलें। राशि स्थानीय लेजर से आती है।'),
'Voice transaction':('बोलकर प्रविष्टि','आवाज़ से लेनदेन जोड़ें','निर्देश दें, विवरण ठीक करें और सहेजने से पहले पुष्टि करें।'),
'Cash-flow forecast':('योजना','अगले चार सप्ताह देखें','पिछले आठ पूरे सप्ताह के लेनदेन पर आधारित नकदी अनुमान।'),
'GSTR-2B review':('ऑफ़लाइन तुलना','चालान के अंतर जाँचें','अपलोड की गई खरीद और GSTR-2B फ़ाइलों की तुलना करें।'),
'Audit log':('गतिविधि','गतिविधि रिकॉर्ड','आयात, प्रश्न, प्रस्ताव और समीक्षा का इतिहास।')},
'kn': {
'Dashboard':('ಅವಲೋಕನ','ನಿಮ್ಮ ವ್ಯಾಪಾರದ ಒಂದು ನೋಟ','ಮಾರಾಟ, ವೆಚ್ಚ ಮತ್ತು ಗ್ರಾಹಕರಿಂದ ಬರಬೇಕಾದ ಹಣವನ್ನು ಅರ್ಥಮಾಡಿಕೊಳ್ಳಿ.'),
"Today's Briefing":('ದೈನಂದಿನ ಆದ್ಯತೆಗಳು','ಇಂದಿನ ಸಾರಾಂಶ','ಲೆಡ್ಜರ್, ನಗದು ಅಂದಾಜು ಮತ್ತು ಇತ್ತೀಚಿನ ಇನ್‌ವಾಯ್ಸ್ ಪರಿಶೀಲನೆಯ ಸೂಚನೆಗಳನ್ನು ನೋಡಿ.'),
'Receivables':('ಗ್ರಾಹಕರ ಸಂಪರ್ಕ','ಗ್ರಾಹಕರ ಬಾಕಿ','ಪಾವತಿಯಾಗದ ಮೊತ್ತ ನೋಡಿ ಮತ್ತು ಪರಿಶೀಲನೆಗಾಗಿ ಜ್ಞಾಪನೆ ತಯಾರಿಸಿ.'),
'Transactions':('ಲೆಕ್ಕಪತ್ರ','ವಹಿವಾಟುಗಳು','ಲೆಡ್ಜರ್ ಆಮದು ಮಾಡಿ, ನಮೂದು ಸೇರಿಸಿ ಮತ್ತು ದಾಖಲೆ ಪರಿಶೀಲಿಸಿ.'),
'Finance questions':('FinCopilot ಅನ್ನು ಕೇಳಿ','ನಿಮ್ಮ ಹಣದ ಬಗ್ಗೆ ಕೇಳಿ','ಪ್ರಶ್ನೆ ಟೈಪ್ ಮಾಡಿ ಅಥವಾ ಮಾತನಾಡಿ. ಮೊತ್ತಗಳು ಸ್ಥಳೀಯ ಲೆಡ್ಜರ್‌ನಿಂದ ಬರುತ್ತವೆ.'),
'Voice transaction':('ಧ್ವನಿ ನಮೂದು','ಧ್ವನಿಯಿಂದ ವಹಿವಾಟು ಸೇರಿಸಿ','ಸೂಚನೆ ನೀಡಿ, ವಿವರ ಸರಿಪಡಿಸಿ ಮತ್ತು ಉಳಿಸುವ ಮೊದಲು ದೃಢೀಕರಿಸಿ.'),
'Cash-flow forecast':('ಯೋಜನೆ','ಮುಂದಿನ ನಾಲ್ಕು ವಾರ ನೋಡಿ','ಹಿಂದಿನ ಎಂಟು ಪೂರ್ಣ ವಾರಗಳ ವಹಿವಾಟುಗಳ ಆಧಾರದ ನಗದು ಅಂದಾಜು.'),
'GSTR-2B review':('ಆಫ್‌ಲೈನ್ ಹೋಲಿಕೆ','ಇನ್‌ವಾಯ್ಸ್ ವ್ಯತ್ಯಾಸ ಪರಿಶೀಲಿಸಿ','ಅಪ್‌ಲೋಡ್ ಮಾಡಿದ ಖರೀದಿ ಮತ್ತು GSTR-2B ಕಡತಗಳನ್ನು ಹೋಲಿಸಿ.'),
'Audit log':('ಚಟುವಟಿಕೆ','ಚಟುವಟಿಕೆ ದಾಖಲೆ','ಆಮದು, ಪ್ರಶ್ನೆ, ಪ್ರಸ್ತಾವನೆ ಮತ್ತು ಪರಿಶೀಲನೆಗಳ ಇತಿಹಾಸ.')}
}

EXTRA = {
'en': {'Date':'Date','Type':'Type','Party':'Party','Item / expense category':'Item / expense category','Quantity':'Quantity','Amount (₹)':'Amount (₹)','Payment mode':'Payment mode','Status':'Status','Save transaction':'Save transaction','Import CSV':'Import CSV','Import transactions':'Import transactions','Transaction ledger':'Transaction ledger','No transactions for this month yet.':'No transactions for this month yet.','sale':'Sale','purchase':'Purchase','expense':'Expense','customer_payment':'Customer payment','supplier_payment':'Supplier payment','cash':'Cash','upi':'UPI','bank':'Bank','credit':'Credit','paid':'Paid','unpaid':'Unpaid'},
'hi': {'Date':'तारीख','Type':'प्रकार','Party':'पार्टी','Item / expense category':'वस्तु / खर्च श्रेणी','Quantity':'मात्रा','Amount (₹)':'राशि (₹)','Payment mode':'भुगतान का तरीका','Status':'स्थिति','Save transaction':'लेनदेन सहेजें','Import CSV':'CSV आयात करें','Import transactions':'लेनदेन आयात करें','Transaction ledger':'लेनदेन लेजर','No transactions for this month yet.':'इस महीने कोई लेनदेन दर्ज नहीं है।','sale':'बिक्री','purchase':'खरीद','expense':'खर्च','customer_payment':'ग्राहक भुगतान','supplier_payment':'आपूर्तिकर्ता भुगतान','cash':'नकद','upi':'UPI','bank':'बैंक','credit':'उधार','paid':'भुगतान हुआ','unpaid':'अवैतनिक'},
'kn': {'Date':'ದಿನಾಂಕ','Type':'ಪ್ರಕಾರ','Party':'ಪಕ್ಷ','Item / expense category':'ವಸ್ತು / ವೆಚ್ಚದ ವರ್ಗ','Quantity':'ಪ್ರಮಾಣ','Amount (₹)':'ಮೊತ್ತ (₹)','Payment mode':'ಪಾವತಿ ವಿಧಾನ','Status':'ಸ್ಥಿತಿ','Save transaction':'ವಹಿವಾಟು ಉಳಿಸಿ','Import CSV':'CSV ಆಮದು ಮಾಡಿ','Import transactions':'ವಹಿವಾಟುಗಳನ್ನು ಆಮದು ಮಾಡಿ','Transaction ledger':'ವಹಿವಾಟು ಲೆಡ್ಜರ್','No transactions for this month yet.':'ಈ ತಿಂಗಳಿಗೆ ಇನ್ನೂ ಯಾವುದೇ ವಹಿವಾಟಿಲ್ಲ.','sale':'ಮಾರಾಟ','purchase':'ಖರೀದಿ','expense':'ವೆಚ್ಚ','customer_payment':'ಗ್ರಾಹಕರ ಪಾವತಿ','supplier_payment':'ಪೂರೈಕೆದಾರರ ಪಾವತಿ','cash':'ನಗದು','upi':'UPI','bank':'ಬ್ಯಾಂಕ್','credit':'ಸಾಲ','paid':'ಪಾವತಿಸಲಾಗಿದೆ','unpaid':'ಪಾವತಿಯಾಗಿಲ್ಲ'}
}
for _language, _items in EXTRA.items():
    STRINGS[_language].update(_items)

# Callers can report untranslated application keys without silently inventing copy.
def missing_keys(keys, language):
    dictionary = STRINGS.get(code(language), STRINGS['en'])
    return sorted(set(keys) - set(dictionary))

for _language, _copy in {
    'en': {'answer_unavailable':'This answer is currently available in English only.'},
    'hi': {'answer_unavailable':'इस उत्तर का अनुवाद अभी उपलब्ध नहीं है। मूल उत्तर अंग्रेज़ी में दिखाया गया है।'},
    'kn': {'answer_unavailable':'ಈ ಉತ್ತರದ ಅನುವಾದ ಇನ್ನೂ ಲಭ್ಯವಿಲ್ಲ. ಮೂಲ ಉತ್ತರವನ್ನು ಇಂಗ್ಲಿಷ್‌ನಲ್ಲಿ ತೋರಿಸಲಾಗಿದೆ.'}
}.items():
    STRINGS[_language].update(_copy)

GST_UI = {
'en': {'warning':'Local review only. GSTIN format is checked, not registration, tax treatment or ITC eligibility. No return is filed.','setup':'Set up or update a regular monthly GST profile','legal':'Legal name','state':'Two-digit state code','save':'Save profile','saved':'Profile saved. GSTIN registration has not been verified.','need':'Create a profile to review invoices.','profile':'GST profile','review':'Review an invoice CSV','download':'Download invoice template','upload':'Invoice CSV','demo':'This file contains fictional demo data','reviewed':'I reviewed this batch against the source invoices','save_invoices':'Save reviewed invoices','saved_invoices':'Saved invoices','none':'No invoices saved for this profile.','id':'Invoice ID for line details'},
'hi': {'warning':'केवल स्थानीय समीक्षा। GSTIN की बनावट जाँची जाती है, पंजीकरण, कर उपचार या ITC पात्रता नहीं। कोई रिटर्न दाखिल नहीं किया जाता।','setup':'नियमित मासिक GST प्रोफ़ाइल बनाएँ या बदलें','legal':'कानूनी नाम','state':'दो अंकों का राज्य कोड','save':'प्रोफ़ाइल सहेजें','saved':'प्रोफ़ाइल सहेजी गई। GSTIN पंजीकरण सत्यापित नहीं है।','need':'चालान जाँचने के लिए प्रोफ़ाइल बनाएँ।','profile':'GST प्रोफ़ाइल','review':'चालान CSV की समीक्षा करें','download':'चालान टेम्पलेट डाउनलोड करें','upload':'चालान CSV','demo':'इस फ़ाइल में काल्पनिक डेमो डेटा है','reviewed':'मैंने इस बैच को मूल चालानों से जाँचा है','save_invoices':'जाँचे गए चालान सहेजें','saved_invoices':'सहेजे गए चालान','none':'इस प्रोफ़ाइल के लिए कोई चालान सहेजा नहीं गया है।','id':'विवरण के लिए चालान ID'},
'kn': {'warning':'ಸ್ಥಳೀಯ ಪರಿಶೀಲನೆ ಮಾತ್ರ. GSTIN ಸ್ವರೂಪ ಪರಿಶೀಲಿಸಲಾಗುತ್ತದೆ; ನೋಂದಣಿ, ತೆರಿಗೆ ಚಿಕಿತ್ಸೆ ಅಥವಾ ITC ಅರ್ಹತೆ ಪರಿಶೀಲಿಸಲಾಗುವುದಿಲ್ಲ. ಯಾವುದೇ ರಿಟರ್ನ್ ಸಲ್ಲಿಸಲಾಗುವುದಿಲ್ಲ.','setup':'ನಿಯಮಿತ ಮಾಸಿಕ GST ಪ್ರೊಫೈಲ್ ರಚಿಸಿ ಅಥವಾ ಬದಲಿಸಿ','legal':'ಕಾನೂನು ಹೆಸರು','state':'ಎರಡು ಅಂಕಿಯ ರಾಜ್ಯ ಕೋಡ್','save':'ಪ್ರೊಫೈಲ್ ಉಳಿಸಿ','saved':'ಪ್ರೊಫೈಲ್ ಉಳಿಸಲಾಗಿದೆ. GSTIN ನೋಂದಣಿ ಪರಿಶೀಲಿಸಿಲ್ಲ.','need':'ಇನ್‌ವಾಯ್ಸ್ ಪರಿಶೀಲಿಸಲು ಪ್ರೊಫೈಲ್ ರಚಿಸಿ.','profile':'GST ಪ್ರೊಫೈಲ್','review':'ಇನ್‌ವಾಯ್ಸ್ CSV ಪರಿಶೀಲಿಸಿ','download':'ಇನ್‌ವಾಯ್ಸ್ ಮಾದರಿ ಡೌನ್‌ಲೋಡ್ ಮಾಡಿ','upload':'ಇನ್‌ವಾಯ್ಸ್ CSV','demo':'ಈ ಕಡತದಲ್ಲಿ ಕಾಲ್ಪನಿಕ ಡೆಮೋ ಮಾಹಿತಿ ಇದೆ','reviewed':'ನಾನು ಈ ಬ್ಯಾಚ್ ಅನ್ನು ಮೂಲ ಇನ್‌ವಾಯ್ಸ್‌ಗಳೊಂದಿಗೆ ಪರಿಶೀಲಿಸಿದ್ದೇನೆ','save_invoices':'ಪರಿಶೀಲಿಸಿದ ಇನ್‌ವಾಯ್ಸ್‌ಗಳನ್ನು ಉಳಿಸಿ','saved_invoices':'ಉಳಿಸಿದ ಇನ್‌ವಾಯ್ಸ್‌ಗಳು','none':'ಈ ಪ್ರೊಫೈಲ್‌ಗೆ ಯಾವುದೇ ಇನ್‌ವಾಯ್ಸ್ ಉಳಿಸಿಲ್ಲ.','id':'ವಿವರಗಳಿಗೆ ಇನ್‌ವಾಯ್ಸ್ ID'}
}

PAGE_COPY['en'] = {
'Dashboard':('Overview','Your business at a glance','Understand sales, spending and money still owed to you.'),
"Today's Briefing":('Daily priorities',"Today's Briefing",'Actionable alerts from your ledger, cash estimate and latest offline invoice review.'),
'Receivables':('Customer follow-up','Receivables','See unpaid balances and prepare a polite reminder for your review.'),
'Transactions':('Bookkeeping','Transactions','Import a ledger, add entries and review everything in one place.'),
'Finance questions':('Ask fincopilot','Ask about your money','Speak or type a question. Every amount comes from the local ledger.'),
'Voice transaction':('Hands-free entry','Add a transaction by voice','Capture a command, correct the details and approve it before anything is saved.'),
'Cash-flow forecast':('Planning','Look four weeks ahead','A simple cash estimate based on your last eight complete weeks of transactions.'),
'GSTR-2B review':('Offline comparison','Review invoice differences','Compare manually uploaded purchase and GSTR-2B records side by side.'),
'Audit log':('Activity','Audit log','A simple history of imports, questions, proposals and reviews.')}

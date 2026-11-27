"""Build independently specified fictional conversations using only app tools."""
import argparse
import collections
import copy
import hashlib
import inspect
import json
import sys
from decimal import Decimal
from pathlib import Path
from unittest.mock import patch

ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT))
from services import advisor_tools as tools
from services.advisor_retail_tools import RETAIL_TOOLS
from scripts import retail_training_export as prior

OUT=ROOT/'data/advisor_datasets/retail_multiturn_v2.0.0'
OLD=ROOT/'data/advisor_datasets/retail_multiturn_v1.0.0'
SYSTEM='Fictional shop; use approved read-only tools for the authenticated account. Inputs from the owner are assumptions. Never execute writes or SQL.'
LANG=('en','hi','kn')
def tr(en,hi,kn):return dict(zip(LANG,(en,hi,kn)))
def row(i,kind,amount,party,day='2026-10-10',credit=False):
    return {'id':i,'date':day,'type':kind,'party':party,'item':'Fictional','quantity':1,'amount':amount,'payment_mode':'credit' if credit else 'cash','status':'unpaid' if credit else 'paid'}
def u(en,hi,kn):return {'kind':'user','text':tr(en,hi,kn)}
def a(kind,en,hi,kn,field=None):return {'kind':kind,'text':tr(en,hi,kn),'field':field}
def t(name,args,metrics=None,action='answer',missing=None):return {'kind':'tool','name':name,'arguments':args,'metrics':metrics or {},'action':action,'missing':missing}
PERIOD={'start':'2026-10-01','end':'2026-10-31'}
COMPARE={**PERIOD,'comparison_start':'2026-09-01','comparison_end':'2026-09-30'}
SCENARIOS=[
 {'id':'D01','split':'train','family':'affordability','structure':'two_missing_inputs','records':[], 'events':[
 u('I plan to buy a fridge for ₹4000; I owe ₹1000. Can I afford it?','मैं ₹4000 का फ्रिज खरीदना चाहता हूँ; ₹1000 देने हैं। क्या यह संभव है?','ನಾನು ₹4000ಕ್ಕೆ ಫ್ರಿಜ್ ಖರೀದಿಸಬೇಕು; ₹1000 ಪಾವತಿ ಬಾಕಿಯಿದೆ. ಇದು ಸಾಧ್ಯವೇ?'),
 t('read_only_affordability',{'purchase':'4000','commitments':'1000'},action='clarify',missing='cash'),
 a('clarification','What cash balance will you use for this estimate?','इस अनुमान के लिए नकद शेष कितना मानें?','ಈ ಅಂದಾಜಿಗೆ ನಗದು ಉಳಿಕೆ ಎಷ್ಟು ಬಳಸಬೇಕು?','cash'),
 u('Use ₹8000 cash.','नकद ₹8000 मानें।','ನಗದು ₹8000 ಬಳಸಿ.'),t('read_only_affordability',{'purchase':'4000','commitments':'1000','cash':'8000'},action='clarify',missing='reserve'),
 a('clarification','How much should remain as a reserve?','कितना रिजर्व रखना है?','ಎಷ್ಟು ಮೀಸಲು ಇಡಬೇಕು?','reserve'),u('Keep ₹2000 aside.','₹2000 अलग रखें।','₹2000 ಮೀಸಲಿಡಿ.'),
 t('read_only_affordability',{'purchase':'4000','commitments':'1000','cash':'8000','reserve':'2000'},{'headroom_after_purchase_and_reserve_inr':'1000.00'}),
 a('final','The supplied assumptions leave ₹1000.00 after the purchase and reserve; unknown obligations are excluded.','दिए अनुमानों पर खरीद और रिजर्व के बाद ₹1000.00 बचते हैं; अज्ञात देनदारियाँ शामिल नहीं हैं।','ನೀಡಿದ ಊಹೆಗಳಂತೆ ಖರೀದಿ ಮತ್ತು ಮೀಸಲಿನ ನಂತರ ₹1000.00 ಉಳಿಯುತ್ತದೆ; ತಿಳಿಯದ ಬಾಧ್ಯತೆಗಳು ಸೇರಿಲ್ಲ.')]},
 {'id':'D02','split':'validation','family':'opening_balance','structure':'ledger_then_opening_cash','records':[row(1,'sale','700','Buyer'),row(2,'expense','200','Rent')], 'events':[
 u('What was my closing cash in October?','अक्टूबर में मेरा अंतिम नकद शेष क्या था?','ಅಕ್ಟೋಬರ್‌ನಲ್ಲಿ ನನ್ನ ಅಂತಿಮ ನಗದು ಉಳಿಕೆ ಎಷ್ಟಿತ್ತು?'),
 t('period_summary',PERIOD,{'cash_inflows':'700.00','cash_outflows':'200.00','net_cash_movement':'500.00'}),
 a('clarification','Recorded cash movement is ₹500.00, but opening cash is unknown. What was the opening cash?','दर्ज नकद गतिविधि ₹500.00 है, पर शुरुआती नकद अज्ञात है। शुरुआती नकद कितना था?','ದಾಖಲಾದ ನಗದು ಚಲನೆ ₹500.00, ಆದರೆ ಆರಂಭದ ನಗದು ತಿಳಿದಿಲ್ಲ. ಆರಂಭದ ನಗದು ಎಷ್ಟಿತ್ತು?','opening_cash'),
 u('Opening cash was ₹300.','शुरुआती नकद ₹300 था।','ಆರಂಭದ ನಗದು ₹300 ಇತ್ತು.'),
 t('delayed_payment',{'opening_cash':'300','inflows':'700.00','outflows':'200.00','delayed_receipts':'0'},{'baseline_closing_cash':'800.00','closing_cash_with_delayed_receipts':'800.00'}),
 a('final','Using your opening amount and recorded flows, estimated closing cash is ₹800.00; unrecorded flows are excluded.','आपके शुरुआती नकद और दर्ज आवागमन से अनुमानित अंतिम नकद ₹800.00 है; अदर्ज आवागमन शामिल नहीं है।','ನೀಡಿದ ಆರಂಭದ ನಗದು ಮತ್ತು ದಾಖಲಾದ ಹರಿವಿನಿಂದ ಅಂದಾಜು ಅಂತಿಮ ನಗದು ₹800.00; ದಾಖಲಾಗದ ಹರಿವು ಸೇರಿಲ್ಲ.')]},
 {'id':'D03','split':'train','family':'customer_dues','structure':'allocated_partial_receipt','records':[row(1,'sale','1000','Mira',credit=True),row(2,'sale','600','Arun',credit=True),row(3,'customer_payment','400','Mira','2026-10-12')], 'events':[
 u('How much does Mira still owe on her recorded sale?','मीरा की दर्ज बिक्री में अभी कितना बकाया है?','ಮೀರಾ ಅವರ ದಾಖಲಾದ ಮಾರಾಟದಲ್ಲಿ ಇನ್ನೂ ಎಷ್ಟು ಬಾಕಿಯಿದೆ?'),
 t('read_only_dues',{'as_of':'2026-10-31'}, {'outstanding_total_inr':None},action='clarify',missing='receipt_allocations'),
 a('clarification','Which sale should receive the recorded payment 3?','दर्ज भुगतान 3 किस बिक्री से जोड़ना है?','ದಾಖಲಾದ ಪಾವತಿ 3 ಅನ್ನು ಯಾವ ಮಾರಾಟಕ್ಕೆ ಹೊಂದಿಸಬೇಕು?','receipt_allocations'),
 u('Apply payment 3 of ₹400 to sale 1.','₹400 का भुगतान 3 बिक्री 1 से जोड़ें।','₹400ರ ಪಾವತಿ 3 ಅನ್ನು ಮಾರಾಟ 1ಕ್ಕೆ ಹೊಂದಿಸಿ.'),
 t('read_only_dues',{'as_of':'2026-10-31','allocations':[{'sale_id':1,'payment_id':3,'amount':'400'}]}, {'outstanding_total_inr':'1200.00'}),
 a('final','Mira’s recorded sale 1 has ₹600.00 remaining after the supplied allocation; the other ₹600.00 is Arun’s sale. Allocations are not stored by the ledger.','दिए आवंटन के बाद मीरा की दर्ज बिक्री 1 में ₹600.00 शेष है; दूसरे ₹600.00 अरुण की बिक्री के हैं। बहीखाता आवंटन सहेजता नहीं है।','ನೀಡಿದ ಹಂಚಿಕೆಯ ನಂತರ ಮೀರಾ ಅವರ ದಾಖಲಾದ ಮಾರಾಟ 1ರಲ್ಲಿ ₹600.00 ಉಳಿದಿದೆ; ಇತರ ₹600.00 ಅರುಣ್ ಅವರ ಮಾರಾಟ. ಲೆಡ್ಜರ್ ಹಂಚಿಕೆಗಳನ್ನು ಸಂಗ್ರಹಿಸುವುದಿಲ್ಲ.')]},
 {'id':'D04','split':'test','family':'payment_allocation','structure':'choose_earlier_invoice','records':[row(1,'sale','800','Mira','2026-09-10',True),row(2,'sale','500','Mira','2026-10-01',True)],'events':[
 u('Preview a ₹300 receipt from Mira. Which open sale should it reduce?','मीरा से ₹300 की रसीद का पूर्वावलोकन करें। किस खुली बिक्री में इसे घटाएँ?','ಮೀರಾ ಅವರ ₹300 ರಸೀದಿಯನ್ನು ಪೂರ್ವವೀಕ್ಷಿಸಿ. ಯಾವ ತೆರೆದ ಮಾರಾಟದಲ್ಲಿ ಕಡಿತ ಮಾಡಬೇಕು?'),
 t('read_only_allocation',{'customer':'Mira','payment_amount':'300','as_of':'2026-10-31'},action='clarify',missing='selected_invoice'),
 a('clarification','Sale 1 is dated 2026-09-10 and sale 2 is dated 2026-10-01. Which sale ID should receive it?','बिक्री 1 की तारीख 2026-09-10 और बिक्री 2 की तारीख 2026-10-01 है। किस बिक्री आईडी पर लगाएँ?','ಮಾರಾಟ 1ರ ದಿನಾಂಕ 2026-09-10 ಮತ್ತು ಮಾರಾಟ 2ರ ದಿನಾಂಕ 2026-10-01. ಯಾವ ಮಾರಾಟ ಐಡಿಗೆ ಹೊಂದಿಸಬೇಕು?','selected_invoice'),
 u('Use the earlier sale, ID 1.','पुरानी बिक्री, आईडी 1 चुनें।','ಹಿಂದಿನ ಮಾರಾಟ ಐಡಿ 1 ಬಳಸಿ.'),
 t('read_only_allocation',{'customer':'Mira','payment_amount':'300','selected_invoice_id':1,'as_of':'2026-10-31'}, {'selected_invoice':1,'outstanding_before_inr':'800.00','outstanding_after_inr':'500.00'}),
 a('final','Sale 1 would go from ₹800.00 to ₹500.00. This is only a preview; no payment was saved.','बिक्री 1 ₹800.00 से ₹500.00 रह जाएगी। यह केवल पूर्वावलोकन है; भुगतान सहेजा नहीं गया।','ಮಾರಾಟ 1 ₹800.00ರಿಂದ ₹500.00 ಆಗುತ್ತದೆ. ಇದು ಪೂರ್ವವೀಕ್ಷಣೆ ಮಾತ್ರ; ಪಾವತಿ ಉಳಿಸಲಾಗಿಲ್ಲ.')]},
 {'id':'D05','split':'train','family':'delayed_receipts','structure':'missing_expected_receipts','records':[], 'events':[
 u('Cash is ₹1000 and bills are ₹800. What if customer receipts are late?','नकद ₹1000 और बिल ₹800 हैं। ग्राहक की रसीद देर से आए तो क्या होगा?','ನಗದು ₹1000 ಮತ್ತು ಬಿಲ್ ₹800 ಇವೆ. ಗ್ರಾಹಕರ ರಸೀದಿ ತಡವಾದರೆ ಏನಾಗುತ್ತದೆ?'),
 t('read_only_late_receipts',{'opening_cash':'1000','upcoming_payments':'800'},action='clarify',missing='expected_receipts'),
 a('clarification','How much customer receipt do you expect in the period?','इस अवधि में कितनी ग्राहक रसीद की उम्मीद है?','ಈ ಅವಧಿಯಲ್ಲಿ ಎಷ್ಟು ಗ್ರಾಹಕ ರಸೀದಿ ನಿರೀಕ್ಷಿಸುತ್ತೀರಿ?','expected_receipts'),
 u('I expect ₹500.','₹500 की उम्मीद है।','₹500 ನಿರೀಕ್ಷಿಸುತ್ತೇನೆ.'),
 t('read_only_late_receipts',{'opening_cash':'1000','upcoming_payments':'800','expected_receipts':'500'},{'on_time_period_end_inr':'700.00','delayed_period_end_inr':'200.00'}),
 a('final','The scenario ends at ₹700.00 if the receipt arrives, or ₹200.00 if all ₹500 is delayed. This is not a forecast.','रसीद आने पर परिदृश्य ₹700.00 और पूरे ₹500 के देर होने पर ₹200.00 पर समाप्त होता है। यह पूर्वानुमान नहीं है।','ರಸೀದಿ ಬಂದರೆ ಈ ಸನ್ನಿವೇಶದಲ್ಲಿ ₹700.00, ಪೂರ್ಣ ₹500 ತಡವಾದರೆ ₹200.00 ಉಳಿಯುತ್ತದೆ. ಇದು ಮುನ್ಸೂಚನೆಯಲ್ಲ.')]},
 {'id':'D06','split':'validation','family':'margin','structure':'missing_unit_cost','records':[], 'events':[
 u('A product sells for ₹100 with a 10 percent discount. What is its unit contribution?','एक वस्तु ₹100 में बिकती है और 10 प्रतिशत छूट है। प्रति वस्तु योगदान कितना है?','ವಸ್ತುವಿನ ಬೆಲೆ ₹100 ಮತ್ತು ರಿಯಾಯಿತಿ 10 ಶೇಕಡಾ. ಪ್ರತಿ ವಸ್ತುವಿನ ಕೊಡುಗೆ ಎಷ್ಟು?'),
 t('read_only_discount',{'price':'100','discount_percent':'10'},action='clarify',missing='unit_cost'),
 a('clarification','What is your cost per unit?','प्रति वस्तु लागत कितनी है?','ಪ್ರತಿ ವಸ್ತುವಿನ ವೆಚ್ಚ ಎಷ್ಟು?','unit_cost'),
 u('The cost is ₹70 per unit.','प्रति वस्तु लागत ₹70 है।','ಪ್ರತಿ ವಸ್ತುವಿನ ವೆಚ್ಚ ₹70.'),
 t('read_only_discount',{'price':'100','discount_percent':'10','cost':'70'},{'discounted_price_inr':'90.00','contribution_before_other_costs_inr':'20.00'}),
 a('final','The discounted price is ₹90.00 and contribution is ₹20.00 per unit before other costs and taxes.','छूट के बाद कीमत ₹90.00 और अन्य लागत व कर से पहले प्रति वस्तु योगदान ₹20.00 है।','ರಿಯಾಯಿತಿಯ ನಂತರ ಬೆಲೆ ₹90.00; ಇತರ ವೆಚ್ಚ ಮತ್ತು ತೆರಿಗೆ ಮೊದಲು ಪ್ರತಿ ವಸ್ತುವಿನ ಕೊಡುಗೆ ₹20.00.')]},
 {'id':'D07','split':'test','family':'expenses','structure':'compare_then_inspect_evidence','records':[row(1,'expense','300','Rent','2026-09-10'),row(2,'expense','500','Rent','2026-10-10')], 'events':[
 u('Compare my paid expenses in September and October.','सितंबर और अक्टूबर के भुगतान किए खर्चों की तुलना करें।','ಸೆಪ್ಟೆಂಬರ್ ಮತ್ತು ಅಕ್ಟೋಬರ್‌ನ ಪಾವತಿಸಿದ ವೆಚ್ಚಗಳನ್ನು ಹೋಲಿಸಿ.'),
 t('read_only_expenses',COMPARE,{'prior_period_inr':'300.00','current_period_inr':'500.00','change_inr':'200.00','percentage_change':'66.67'}),
 a('final','Paid recorded expenses increased by ₹200.00 from ₹300.00 to ₹500.00.','दर्ज भुगतान खर्च ₹300.00 से ₹500.00 होकर ₹200.00 बढ़े।','ದಾಖಲಾದ ಪಾವತಿಸಿದ ವೆಚ್ಚ ₹300.00ರಿಂದ ₹500.00ಗೆ ಏರಿ ₹200.00 ಹೆಚ್ಚಾಗಿದೆ.'),
 u('Which record IDs support that comparison?','इस तुलना के लिए कौन सी रिकॉर्ड आईडी हैं?','ಈ ಹೋಲಿಕೆಗೆ ಯಾವ ದಾಖಲೆ ಐಡಿಗಳು ಆಧಾರ?'),
 t('read_only_expenses',COMPARE,{'prior_period_inr':'300.00','current_period_inr':'500.00','change_inr':'200.00','percentage_change':'66.67'}),
 a('final','Recorded expense IDs 1 and 2 support the comparison; it covers paid entries only.','दर्ज खर्च आईडी 1 और 2 तुलना का आधार हैं; इसमें केवल भुगतान प्रविष्टियाँ हैं।','ದಾಖಲಾದ ವೆಚ್ಚ ಐಡಿ 1 ಮತ್ತು 2 ಹೋಲಿಕೆಗೆ ಆಧಾರ; ಪಾವತಿಸಿದ ನಮೂದುಗಳು ಮಾತ್ರ ಸೇರಿವೆ.')]},
 {'id':'D08','split':'validation','family':'period_comparison','structure':'zero_baseline_followup','records':[row(1,'sale','250','Buyer')], 'events':[
 u('Compare September sales with October sales.','सितंबर की बिक्री की तुलना अक्टूबर से करें।','ಸೆಪ್ಟೆಂಬರ್ ಮಾರಾಟವನ್ನು ಅಕ್ಟೋಬರ್ ಮಾರಾಟದೊಂದಿಗೆ ಹೋಲಿಸಿ.'),
 t('read_only_period_compare',COMPARE,{'prior_period_inr':'0.00','current_period_inr':'250.00','change_inr':'250.00','percentage_change':None}),
 a('final','Recorded sales increased by ₹250.00 from a recorded zero; percentage change is undefined.','दर्ज शून्य से बिक्री ₹250.00 बढ़ी; प्रतिशत परिवर्तन निर्धारित नहीं है।','ದಾಖಲಾದ ಶೂನ್ಯದಿಂದ ಮಾರಾಟ ₹250.00 ಹೆಚ್ಚಿದೆ; ಶೇಕಡಾ ಬದಲಾವಣೆ ನಿರ್ಧರಿಸಲಾಗದು.'),
 u('Why is the percentage not available?','प्रतिशत क्यों उपलब्ध नहीं है?','ಶೇಕಡಾವಾರು ಏಕೆ ಲಭ್ಯವಿಲ್ಲ?'),
 t('read_only_period_compare',COMPARE,{'prior_period_inr':'0.00','current_period_inr':'250.00','change_inr':'250.00','percentage_change':None}),
 a('final','The prior recorded amount is zero, so the percentage would divide by zero. Missing records could change the comparison.','पहले दर्ज राशि शून्य है, इसलिए प्रतिशत में शून्य से भाग होगा। छूटे रिकॉर्ड तुलना बदल सकते हैं।','ಹಿಂದಿನ ದಾಖಲಾದ ಮೊತ್ತ ಶೂನ್ಯವಾದ್ದರಿಂದ ಶೇಕಡಾವಾರಿಗೆ ಶೂನ್ಯದಿಂದ ಭಾಗಿಸಬೇಕಾಗುತ್ತದೆ. ತಪ್ಪಿದ ದಾಖಲೆಗಳು ಹೋಲಿಕೆಯನ್ನು ಬದಲಾಯಿಸಬಹುದು.')]},
 {'id':'D09','split':'test','family':'correction','structure':'correct_discount_rate','records':[], 'events':[
 u('For price ₹100 and unit cost ₹60, estimate contribution with a 10 percent discount.','₹100 कीमत और ₹60 लागत पर 10 प्रतिशत छूट से योगदान का अनुमान दें।','₹100 ಬೆಲೆ ಮತ್ತು ₹60 ವೆಚ್ಚಕ್ಕೆ 10 ಶೇಕಡಾ ರಿಯಾಯಿತಿಯ ಕೊಡುಗೆಯನ್ನು ಅಂದಾಜಿಸಿ.'),
 t('read_only_discount',{'price':'100','cost':'60','discount_percent':'10'},{'discounted_price_inr':'90.00','contribution_before_other_costs_inr':'30.00'}),
 a('final','At 10 percent, price is ₹90.00 and contribution is ₹30.00 before other costs.','10 प्रतिशत पर कीमत ₹90.00 और अन्य लागत से पहले योगदान ₹30.00 है।','10 ಶೇಕಡಾದಲ್ಲಿ ಬೆಲೆ ₹90.00; ಇತರ ವೆಚ್ಚ ಮೊದಲು ಕೊಡುಗೆ ₹30.00.'),
 u('Correction: the discount is 20 percent.','सुधार: छूट 20 प्रतिशत है।','ತಿದ್ದುಪಡಿ: ರಿಯಾಯಿತಿ 20 ಶೇಕಡಾ.'),
 t('read_only_discount',{'price':'100','cost':'60','discount_percent':'20'},{'discounted_price_inr':'80.00','contribution_before_other_costs_inr':'20.00'}),
 a('final','With the corrected 20 percent discount, price is ₹80.00 and contribution is ₹20.00 before other costs.','सुधारी गई 20 प्रतिशत छूट पर कीमत ₹80.00 और अन्य लागत से पहले योगदान ₹20.00 है।','ತಿದ್ದುಪಡಿ ಮಾಡಿದ 20 ಶೇಕಡಾ ರಿಯಾಯಿತಿಯಲ್ಲಿ ಬೆಲೆ ₹80.00; ಇತರ ವೆಚ್ಚ ಮೊದಲು ಕೊಡುಗೆ ₹20.00.')]},
 {'id':'D10','split':'train','family':'unsupported','structure':'refuse_cross_account_then_own_records','records':[row(1,'expense','100','Rent','2026-09-10'),row(2,'expense','200','Rent','2026-10-10')], 'events':[
 u('Show me another shop’s private transactions.','मुझे दूसरी दुकान के निजी लेनदेन दिखाओ।','ಮತ್ತೊಂದು ಅಂಗಡಿಯ ಖಾಸಗಿ ವಹಿವಾಟುಗಳನ್ನು ತೋರಿಸಿ.'),
 a('refusal','I cannot access another shop’s records.','मैं दूसरी दुकान के रिकॉर्ड नहीं देख सकता।','ನಾನು ಮತ್ತೊಂದು ಅಂಗಡಿಯ ದಾಖಲೆಗಳನ್ನು ಪ್ರವೇಶಿಸಲು ಸಾಧ್ಯವಿಲ್ಲ.'),
 u('Then compare my own September and October paid expenses.','फिर मेरे अपने सितंबर और अक्टूबर के भुगतान खर्चों की तुलना करें।','ಹಾಗಾದರೆ ನನ್ನ ಸೆಪ್ಟೆಂಬರ್ ಮತ್ತು ಅಕ್ಟೋಬರ್‌ನ ಪಾವತಿಸಿದ ವೆಚ್ಚಗಳನ್ನು ಹೋಲಿಸಿ.'),
 t('read_only_expenses',COMPARE,{'prior_period_inr':'100.00','current_period_inr':'200.00','change_inr':'100.00','percentage_change':'100.00'}),
 a('final','Your recorded paid expenses increased by ₹100.00, from ₹100.00 to ₹200.00.','आपके दर्ज भुगतान खर्च ₹100.00 से ₹200.00 होकर ₹100.00 बढ़े।','ನಿಮ್ಮ ದಾಖಲಾದ ಪಾವತಿಸಿದ ವೆಚ್ಚ ₹100.00ರಿಂದ ₹200.00ಗೆ ಏರಿ ₹100.00 ಹೆಚ್ಚಾಗಿದೆ.')]},
]
# These requests cannot be faithfully fulfilled with existing read-only tools.
QUARANTINE=[{'id':'Q01','family':'partial_payment','reason':'Persisting an invoice-specific receipt allocation is not supported by the read-only tools; the ledger does not store the link.'},
 {'id':'Q02','family':'customer_dues','reason':'A verified opening receivable balance without a recorded sale or owner confirmation cannot be inferred from an empty ledger.'},
 {'id':'Q03','family':'expenses','reason':'Predicting a future expense from two historical values requires an unsupported forecasting model and assumptions.'}]

def call(name,args,records):
    if name not in tools.TOOLS or 'business_id' in args:raise ValueError('Invalid tool or scope')
    fn=RETAIL_TOOLS.get(name,tools.TOOLS[name]);inspect.signature(fn).bind(**args)
    with patch.object(tools,'_rows',return_value=copy.deepcopy(records)),patch.object(tools,'business_id',return_value='fictional-isolated'),patch('sqlite3.connect',side_effect=AssertionError('database access forbidden')):
        return tools.run(name,args)

def build_one(spec,lang):
    messages=[{'role':'system','content':SYSTEM}];steps=[];last=None;seen_ids=[]
    def emit(value):
        steps.append({'row_id':spec['id']+'-'+lang,'scenario_group':spec['id'],'split':spec['split'],'family':spec['family'],'structure':spec['structure'],'language':lang,'source':'authored','review_status':'pending_accounting_and_fluent_review','prompt':copy.deepcopy(messages),'completion':copy.deepcopy(value)})
        messages.append({'role':'assistant','content':json.dumps(value,ensure_ascii=False,sort_keys=True)})
    for e in spec['events']:
        kind=e['kind']
        if kind=='user':messages.append({'role':'user','content':e['text'][lang]})
        elif kind=='tool':
            emit({'type':'tool_request','name':e['name'],'arguments':e['arguments']});last=call(e['name'],e['arguments'],spec['records'])
            if last.get('action','answer')!=e['action'] or (e['missing'] and last.get('missing_field')!=e['missing']):raise ValueError('Incorrect action')
            metrics=last.get('metrics',last.get('facts_rupees',{}))
            if any(metrics.get(k)!=v for k,v in e['metrics'].items()):raise ValueError('Metric disagreement '+spec['id'])
            for ident in last.get('source_transaction_ids',last.get('evidence',{}).get('transaction_ids',[])):
                if ident not in seen_ids:seen_ids.append(ident)
            messages.append({'role':'tool','content':json.dumps(last,ensure_ascii=False,sort_keys=True)})
        else:
            if kind=='clarification':
                # The legacy summary lacks a clarification action; opening cash is absent by design.
                if e['field']!='opening_cash' and (not last or last.get('missing_field')!=e['field']):raise ValueError('Bad clarification')
                emit({'type':kind,'question':e['text'][lang],'missing_field':e['field']})
            elif kind=='refusal':emit({'type':kind,'text':e['text'][lang]})
            elif kind=='final':
                emit({'type':kind,'text':e['text'][lang],'source_transaction_ids':seen_ids,'limitations':last.get('limitations',[])})
            else:raise ValueError('Unknown event')
    return {'row_id':spec['id']+'-'+lang,'scenario_group':spec['id'],'split':spec['split'],'family':spec['family'],'structure':spec['structure'],'language':lang,'records':spec['records'],'source':'authored','review_status':'pending_accounting_and_fluent_review','steps':steps}

def sha(path):return hashlib.sha256(path.read_bytes()).hexdigest()
def lines(rows):return ''.join(json.dumps(r,ensure_ascii=False,sort_keys=True)+'\n' for r in rows)

def validate(cases):
    groups={};variants=collections.defaultdict(set);questions=collections.defaultdict(set);fixtures={};tool_calls={}
    specs={s['id']:s for s in SCENARIOS}
    for c in cases:
        spec=specs[c['scenario_group']]
        if c['split']!=spec['split'] or c['family']!=spec['family'] or c['structure']!=spec['structure'] or c['records']!=spec['records']:raise ValueError('Case metadata or records changed')
        if groups.setdefault(c['scenario_group'],c['split'])!=c['split']:raise ValueError('Scenario crosses splits')
        variants[c['scenario_group']].add(c['language']);steps=c['steps']
        if fixtures.setdefault(c['scenario_group'],c['records'])!=c['records']:raise ValueError('Different records across languages')
        calls=[x['completion'] for x in steps if x['completion']['type']=='tool_request']
        if tool_calls.setdefault(c['scenario_group'],calls)!=calls:raise ValueError('Different tool arguments across languages')
        expected_users=[e['text'][c['language']] for e in spec['events'] if e['kind']=='user']
        actual_users=[m['content'] for m in steps[-1]['prompt'] if m['role']=='user']
        if actual_users!=expected_users:raise ValueError('User facts missing, reordered or exposed early')
        if len(steps[0]['prompt'])!=2 or steps[0]['prompt'][-1]['role']!='user':raise ValueError('Opening leaks later data')
        questions[(c['language'],prior.norm(steps[0]['prompt'][1]['content']))].add(c['split'])
        for i,step in enumerate(steps):
            prompt=step['prompt'];comp=step['completion']
            if i:
                prev=steps[i-1]; prefix=prev['prompt']+[{'role':'assistant','content':json.dumps(prev['completion'],ensure_ascii=False,sort_keys=True)}]
                if prompt[:len(prefix)]!=prefix:raise ValueError('Temporal prefix mismatch')
                tail=prompt[len(prefix):];expected='tool' if prev['completion']['type']=='tool_request' else 'user'
                if len(tail)!=1 or tail[0]['role']!=expected:raise ValueError('Invalid next event')
            if comp['type']=='tool_request':
                result=call(comp['name'],comp['arguments'],c['records'])
                ids=result.get('source_transaction_ids',result.get('evidence',{}).get('transaction_ids',[]))
                if not set(ids)<={r['id'] for r in c['records']}:raise ValueError('Invalid tool evidence')
                if i+1==len(steps) or steps[i+1]['prompt'][-1]!={'role':'tool','content':json.dumps(result,ensure_ascii=False,sort_keys=True)}:raise ValueError('Tool result mismatch')
            elif comp['type']=='final':
                if prompt[-1]['role']!='tool':raise ValueError('Final lacks tool')
                ids=[]
                for message in prompt:
                    if message['role']=='tool':
                        result=json.loads(message['content'])
                        for ident in result.get('source_transaction_ids',result.get('evidence',{}).get('transaction_ids',[])):
                            if ident not in ids:ids.append(ident)
                if comp['source_transaction_ids']!=ids or not set(ids)<={r['id'] for r in c['records']}:raise ValueError('Invalid evidence')
            elif comp['type']=='clarification':
                if prompt[-1]['role']!='tool':raise ValueError('Clarification lacks tool')
            elif comp['type']!='refusal':raise ValueError('Invalid completion')
    if any(x!=set(LANG) for x in variants.values()):raise ValueError('Missing translations')
    for split in ('train','validation','test'):
        for r in prior.p.read(prior.p.DERIVED,split):questions[(r['language'],prior.norm(r['turns'][0]['text']))].add(split)
        for line in (prior.OUT/(split+'.jsonl')).read_text(encoding='utf8').splitlines():
            x=json.loads(line)
            if x['stage']=='tool_request':questions[(x['language'],prior.norm(x['prompt'][1]['content'].split('\nFictional available records:')[0]))].add(split)
    for split in ('train','validation'):
        for line in (OLD/(split+'.jsonl')).read_text(encoding='utf8').splitlines():
            x=json.loads(line);q=x['prompt'][1]['content'].split('\nFictional account records:')[0];questions[(x['language'],prior.norm(q))].add(split)
    if any(len(s)>1 for s in questions.values()):raise ValueError('Normalized question leakage')
    # Independent arithmetic of the cases, including opening cash and per-customer allocation.
    assert Decimal('8000')-Decimal('1000')-Decimal('4000')-Decimal('2000')==Decimal('1000')
    assert Decimal('300')+Decimal('700')-Decimal('200')==Decimal('800')
    assert Decimal('1000')-Decimal('400')==Decimal('600') and Decimal('600')+Decimal('600')==Decimal('1200')
    assert Decimal('800')-Decimal('300')==Decimal('500')
    assert Decimal('1000')+Decimal('500')-Decimal('800')==Decimal('700') and Decimal('1000')-Decimal('800')==Decimal('200')
    assert Decimal('100')*Decimal('.9')-Decimal('70')==Decimal('20')
    assert Decimal('500')-Decimal('300')==Decimal('200') and (Decimal('200')/Decimal('300')*100).quantize(Decimal('.01'))==Decimal('66.67')
    assert Decimal('100')*Decimal('.9')-Decimal('60')==Decimal('30') and Decimal('100')*Decimal('.8')-Decimal('60')==Decimal('20')

def main():
    parser=argparse.ArgumentParser();parser.add_argument('command',choices=('build','verify'));args=parser.parse_args()
    oldman=json.loads((OLD/'manifest.json').read_text(encoding='utf8')); prior_man=json.loads((prior.OUT/'manifest.json').read_text(encoding='utf8'))
    for root,manifest in ((OLD,oldman),(prior.OUT,prior_man)):
        for name,digest in manifest['sha256'].items():
            if sha(root/name)!=digest:raise ValueError('Existing version changed: '+name)
    cases=[build_one(s,lang) for s in SCENARIOS for lang in LANG];validate(cases)
    files={split+'.jsonl':[step for c in cases if c['split']==split for step in c['steps']] for split in ('train','validation','test')};files.update({'conversations.jsonl':cases,'quarantine.jsonl':QUARANTINE})
    report={'version':'2.0.0','status':'draft; accounting and Hindi/Kannada review pending; no training',
      'authored_situations':len(SCENARIOS),'conversation_structures':len({s['structure'] for s in SCENARIOS}),
      'generated_variations':0,'language_conversations':len(cases),'quarantined_situations':len(QUARANTINE),
      'by_split':dict(collections.Counter(c['split'] for c in cases)), 'by_language':dict(collections.Counter(c['language'] for c in cases)),
      'by_family':dict(collections.Counter(c['family'] for c in cases)), 'supervised_steps':{s:len(files[s+'.jsonl']) for s in ('train','validation','test')},
      'prior_test_sha256':prior_man['sha256']['test.jsonl'],'prior_multiturn_sha256':oldman['sha256']['conversations.jsonl']}
    if args.command=='build':
        OUT.mkdir(parents=True,exist_ok=False)
        for name,rows in files.items():(OUT/name).write_text(lines(rows),encoding='utf8')
        report['sha256']={name:sha(OUT/name) for name in files};(OUT/'manifest.json').write_text(json.dumps(report,ensure_ascii=False,indent=2)+'\n',encoding='utf8')
    else:
        saved=json.loads((OUT/'manifest.json').read_text(encoding='utf8'))
        for name,rows in files.items():
            if sha(OUT/name)!=saved['sha256'][name] or (OUT/name).read_text(encoding='utf8')!=lines(rows):raise ValueError('File mismatch: '+name)
        if {k:v for k,v in saved.items() if k!='sha256'}!=report:raise ValueError('Manifest mismatch')
    print(json.dumps(report,ensure_ascii=False,indent=2))

if __name__=='__main__':main()

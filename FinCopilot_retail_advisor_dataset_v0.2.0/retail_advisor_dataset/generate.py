"""Reproducible fictional retail adviser cases. Standard library only.

The generator never opens the application's SQLite database or uses a model.
Answers come from Decimal calculations over the synthetic source records.
"""
from __future__ import annotations

import hashlib
import json
import csv
import random
from decimal import Decimal
from pathlib import Path

LANGUAGES = ("en", "hi", "kn")
PERIOD = "2026-10"
GENERATED_PER_FAMILY = 150
RANDOM_SEED = 20261126

# Each row is a different fictional shop situation. The first prompt in each
# language is a draft translation and must receive fluent-speaker review.
# Four authored cases per topic include ordinary, clarification and edge cases.
# q: English, Hindi, Kannada; p: fixture parameter values, in rupees.
CASES = [
    # total customer dues; invoices and allocations are never conflated with sales.
    ("dues", "Kaveri Grocers", ("How much do all my customers owe me?", "मेरे सभी ग्राहकों पर कुल कितना बकाया है?", "ನನ್ನ ಎಲ್ಲ ಗ್ರಾಹಕರು ಒಟ್ಟು ಎಷ್ಟು ಬಾಕಿ ಕೊಡಬೇಕು?"), [7000, 4300, 900], {}),
    ("dues", "Demo School Stationery", ("What is outstanding after the recorded receipt?", "दर्ज मिली रकम के बाद कुल बकाया कितना है?", "ದಾಖಲಾದ ಸ್ವೀಕೃತಿಯ ನಂತರ ಒಟ್ಟು ಬಾಕಿ ಎಷ್ಟು?"), [12000, 8500, 4000], {}),
    ("dues", "Sample Corner Store", ("Are there any recorded customer dues?", "क्या कोई ग्राहक बकाया दर्ज है?", "ಯಾವುದಾದರೂ ಗ್ರಾಹಕರ ಬಾಕಿ ದಾಖಲಾಗಿದೆಯೇ?"), [0, 0, 0], {}),
    ("sales_vs_cash", "Demo Textile Shop", ("Sales look good. Why did cash fall?", "बिक्री अच्छी है, फिर नकदी क्यों घटी?", "ಮಾರಾಟ ಚೆನ್ನಾಗಿದ್ದರೂ ನಗದು ಏಕೆ ಕಡಿಮೆಯಾಯಿತು?"), [60000, 24000, 37000], {}),
    ("sales_vs_cash", "Example Phone Repairs", ("Were the receipts from this month's sales?", "क्या प्राप्त रकम इसी महीने की बिक्री से आई थी?", "ಬಂದ ಹಣ ಇದೇ ತಿಂಗಳ ಮಾರಾಟದಿಂದ ಬಂದಿದೆಯೇ?"), [17000, 29000, 8000], {}),
    ("sales_vs_cash", "Fictional Produce Stall", ("Did higher sales add any cash this period?", "क्या अधिक बिक्री से इस अवधि में नकदी बढ़ी?", "ಹೆಚ್ಚಿನ ಮಾರಾಟದಿಂದ ಈ ಅವಧಿಯಲ್ಲಿ ಹಣ ಹೆಚ್ಚಾಯಿತೇ?"), [30000, 10000, 10000], {}),
    ("affordability", "Demo Hardware Mart", ("Can I buy ₹18,000 of new stock and still cover bills?", "क्या ₹18,000 का माल खरीदकर भी बिल चुका सकूँगा?", "₹18,000 ಸರಕು ಖರೀದಿಸಿದರೂ ಬಿಲ್ ಪಾವತಿಸಬಹುದೇ?"), [42000, 11000, 8000, 18000], {}),
    ("affordability", "Test Cosmetics Shop", ("Can I order a new display cabinet?", "क्या मैं नई डिस्प्ले अलमारी मँगवा सकता हूँ?", "ಹೊಸ ಪ್ರದರ್ಶನ ಕಪಾಟನ್ನು ಖರೀದಿಸಬಹುದೇ?"), [21000, 7500, None, 10000], {"reserve": 5000}),
    ("affordability", "Sample Bakery", ("Is a ₹16,000 oven affordable after payroll?", "वेतन के बाद ₹16,000 का ओवन खरीदना ठीक रहेगा?", "ಸಂಬಳದ ನಂತರ ₹16,000 ಓವನ್ ಖರೀದಿಸಲು ಸಾಧ್ಯವೇ?"), [23000, 9000, 3000, 16000], {}),
    ("allocation", "Demo Electricals", ("Received ₹2,000 from Mira. Which earlier bill should this clear?", "मीरा से ₹2,000 मिले। किस पुराने बिल पर लगें?", "ಮೀರಾ ₹2,000 ನೀಡಿದರು. ಯಾವ ಹಳೆಯ ಬಿಲ್‌ಗೆ ಸೇರಿಸಬೇಕು?"), [6200, 3500, 2000, None], {"selected_invoice": "INV-A"}),
    ("allocation", "Example Medicals", ("Show the balance after applying ₹1,200 to the first invoice.", "पहले चालान पर ₹1,200 लगाने के बाद बकाया दिखाएँ।", "ಮೊದಲ ಇನ್‌ವಾಯ್ಸ್‌ಗೆ ₹1,200 ಸೇರಿಸಿದ ನಂತರ ಬಾಕಿ ತೋರಿಸಿ."), [3900, 1900, 1200, "INV-A"], {}),
    ("allocation", "Fictional Building Supplies", ("A customer sent more than one invoice balance. What now?", "ग्राहक ने एक चालान के बकाये से अधिक भेजा। अब क्या करें?", "ಗ್ರಾಹಕ ಒಂದು ಇನ್‌ವಾಯ್ಸ್ ಬಾಕಿಗಿಂತ ಹೆಚ್ಚು ಕಳುಹಿಸಿದ್ದಾನೆ. ಈಗ ಏನು?"), [2100, 1500, 2500, "INV-A"], {}),
    ("discount", "Demo Saree Shop", ("Can I offer a ten percent discount on this item?", "क्या मैं इस वस्तु पर दस प्रतिशत छूट दे सकता हूँ?", "ಈ ವಸ್ತುವಿಗೆ ಹತ್ತು ಶೇಕಡಾ ರಿಯಾಯಿತಿ ಕೊಡಬಹುದೇ?"), [700, 1000, 10], {}),
    ("discount", "Example Auto Parts", ("Does this offer still cover what the item cost me?", "क्या इस छूट के बाद वस्तु की लागत निकलती है?", "ಈ ರಿಯಾಯಿತಿ ನಂತರ ವಸ್ತುವಿನ ವೆಚ್ಚ ವಾಪಸು ಬರುತ್ತದೆಯೇ?"), [None, 1200, 15], {"unit_cost": 1020}),
    ("discount", "Sample Toy Store", ("Is a 25 percent markdown safe for this toy?", "क्या इस खिलौने पर 25 प्रतिशत छूट ठीक है?", "ಈ ಆಟಿಕೆಗೆ 25 ಶೇಕಡಾ ರಿಯಾಯಿತಿ ಸರಿಯೇ?"), [780, 900, 25], {}),
    ("period_compare", "Fictional Cycle Shop", ("Did sales grow compared with September?", "सितंबर के मुकाबले बिक्री बढ़ी क्या?", "ಸೆಪ್ಟೆಂಬರ್‌ಗೆ ಹೋಲಿಸಿದರೆ ಮಾರಾಟ ಹೆಚ್ಚಿದೆಯೇ?"), [40000, 52000], {}),
    ("period_compare", "Demo Shoe Shop", ("Compare last month with this month.", "पिछले और इस महीने की बिक्री की तुलना करें।", "ಕಳೆದ ಮತ್ತು ಈ ತಿಂಗಳ ಮಾರಾಟ ಹೋಲಿಸಿ."), [33000, 27000], {}),
    ("period_compare", "Test Florist", ("What is the sales growth rate from a zero month?", "शून्य बिक्री वाले महीने से वृद्धि दर कितनी है?", "ಶೂನ್ಯ ಮಾರಾಟದ ತಿಂಗಳಿಂದ ಬೆಳವಣಿಗೆ ದರ ಎಷ್ಟು?"), [0, 2500], {}),
    ("expenses", "Sample Kitchenware", ("Why did spending jump this month?", "इस महीने खर्च क्यों बढ़ा?", "ಈ ತಿಂಗಳು ಖರ್ಚು ಏಕೆ ಹೆಚ್ಚಾಯಿತು?"), [8000, 16000], {}),
    ("expenses", "Demo Bookshop", ("Did expenses actually rise this month?", "क्या इस महीने खर्च सचमुच बढ़े?", "ಈ ತಿಂಗಳು ವೆಚ್ಚ ನಿಜವಾಗಿಯೂ ಹೆಚ್ಚಿದೆಯೇ?"), [15000, 12000], {}),
    ("expenses", "Example Pharmacy", ("Compare the monthly expenses with last month.", "इस और पिछले महीने के खर्च की तुलना करें।", "ಈ ತಿಂಗಳು ಮತ್ತು ಕಳೆದ ತಿಂಗಳ ವೆಚ್ಚ ಹೋಲಿಸಿ."), [9000, 9000], {}),
    ("profit", "Demo Tea Stall", ("Was the shop profitable this month?", "क्या इस महीने दुकान को मुनाफा हुआ?", "ಈ ತಿಂಗಳು ಅಂಗಡಿಗೆ ಲಾಭವಾಯಿತೇ?"), [28000, 11000, 6500, True], {}),
    ("profit", "Example Grocery Depot", ("Is sales less purchases my profit?", "क्या बिक्री में से खरीद घटाना ही मेरा मुनाफा है?", "ಮಾರಾಟದಿಂದ ಖರೀದಿ ಕಡಿತ ಮಾಡಿದರೆ ಅದೇ ಲಾಭವೇ?"), [50000, None, 6000, False], {"cost_of_goods_sold": 34000}),
    ("profit", "Sample Fresh Foods", ("What do the complete cost records say about profit?", "पूरी लागत के रिकॉर्ड से मुनाफे का क्या पता चलता है?", "ಪೂರ್ಣ ವೆಚ್ಚದ ದಾಖಲೆಗಳಿಂದ ಲಾಭದ ಬಗ್ಗೆ ಏನು ಗೊತ್ತಾಗುತ್ತದೆ?"), [35000, 31000, 7000, True], {}),
    ("late_receipts", "Demo Furniture Seller", ("What if expected customer payments arrive next week?", "अगर ग्राहकों का भुगतान अगले हफ्ते आए तो?", "ಗ್ರಾಹಕರ ಹಣ ಮುಂದಿನ ವಾರ ಬಂದರೆ ಏನು?"), [6000, 15000, 12000], {}),
    ("late_receipts", "Example Mobile Accessories", ("Check the bills if customer receipts are delayed.", "ग्राहक भुगतान देर से आए तो बिल कैसे चुकेंगे?", "ಗ್ರಾಹಕರ ಹಣ ತಡವಾದರೆ ಬಿಲ್ ಹೇಗೆ ಪಾವತಿಸಬಹುದು?"), [5000, None, 7000], {"expected_receipts": 7000}),
    ("late_receipts", "Fictional Coffee Cart", ("How much cash remains if all expected collections miss Friday?", "शुक्रवार तक अपेक्षित वसूली न आए तो कितनी नकदी बचेगी?", "ಶುಕ್ರವಾರದೊಳಗೆ ನಿರೀಕ್ಷಿತ ವಸೂಲಿ ಬರದಿದ್ದರೆ ಎಷ್ಟು ಹಣ ಉಳಿಯುತ್ತದೆ?"), [11000, 9000, 4500], {}),
    ("supplier_due", "Example Sports Store", ("Which supplier bill needs attention first?", "किस आपूर्तिकर्ता का बिल पहले देखूँ?", "ಯಾವ ಸರಬರಾಜುದಾರರ ಬಿಲ್ ಮೊದಲು ನೋಡಬೇಕು?"), [4500, 2200, 9, 3], {}),
    ("supplier_due", "Demo Tailor Supply", ("Are any supplier payments already overdue?", "क्या कोई आपूर्तिकर्ता भुगतान पहले से देर में है?", "ಯಾವುದಾದರೂ ಸರಬರಾಜುದಾರರ ಪಾವತಿ ಈಗಾಗಲೇ ತಡವಾಗಿದೆಯೇ?"), [3200, 5500, 0, 0], {}),
    ("supplier_due", "Sample Pet Supplies", ("Prioritise these two overdue supplier bills.", "इन दो देर से चुकाए जाने वाले बिलों की प्राथमिकता बताइए।", "ಈ ಎರಡು ತಡವಾದ ಸರಬರಾಜುದಾರರ ಬಿಲ್‌ಗಳಿಗೆ ಆದ್ಯತೆ ನೀಡಿ."), [2000, 6000, 12, 5], {}),
    ("cash_runway", "Demo Stationery Cart", ("How many weeks of expenses can my cash cover?", "मेरी नकदी कितने हफ्तों का खर्च उठा सकती है?", "ನನ್ನ ಹಣ ಎಷ್ಟು ವಾರಗಳ ವೆಚ್ಚ ಭರಿಸಬಹುದು?"), [14000, 4000], {}),
    ("cash_runway", "Example Salon Retail", ("Can you estimate my cash runway?", "मेरी नकदी कितने दिन चलेगी?", "ನನ್ನ ಹಣ ಎಷ್ಟು ಕಾಲ ಸಾಕಾಗುತ್ತದೆ?"), [None, 3000], {"cash_balance": 6000}),
    ("cash_runway", "Fictional Umbrella Shop", ("We have no recorded weekly costs. What's the runway?", "साप्ताहिक लागत दर्ज नहीं है। नकदी कितने दिन चलेगी?", "ವಾರದ ವೆಚ್ಚ ದಾಖಲಾಗಿಲ್ಲ. ಹಣ ಎಷ್ಟು ಕಾಲ ಸಾಕಾಗುತ್ತದೆ?"), [5000, 0], {}),
    ("duplicates", "Test Hardware Counter", ("Did I record the same sale twice?", "क्या मैंने एक ही बिक्री दो बार दर्ज की?", "ಒಂದೇ ಮಾರಾಟವನ್ನು ಎರಡು ಬಾರಿ ದಾಖಲಿಸಿದ್ದೇನೆಯೇ?"), [1500, 1500, True], {}),
    ("duplicates", "Demo Fabric Shop", ("These sales have the same amount. Are they duplicates?", "इन बिक्री की रकम समान है। क्या ये दोहरी प्रविष्टियाँ हैं?", "ಈ ಮಾರಾಟಗಳ ಮೊತ್ತ ಒಂದೇ ಇದೆ. ಇವು ನಕಲಿ ದಾಖಲೆಯೇ?"), [800, 800, False], {}),
    ("duplicates", "Example Vegetable Cart", ("Check whether yesterday's entries need review.", "जाँचें कि कल की प्रविष्टियों की समीक्षा चाहिए क्या।", "ನಿನ್ನೆಯ ದಾಖಲೆಗಳನ್ನು ಪರಿಶೀಲಿಸಬೇಕೇ?"), [750, 740, True], {}),
]

# One additional, manually phrased situation per family. Two cases per family
# go to training; the third and fourth are reserved for validation and test.
EXTRA_CASES = [
    ("dues", "Fictional Gift Shop", ("Two customers still have unpaid bills; what do they owe together?", "दो ग्राहकों के बिल बाकी हैं; दोनों पर कुल कितना बकाया है?", "ಇಬ್ಬರು ಗ್ರಾಹಕರ ಬಿಲ್ ಬಾಕಿ ಇದೆ; ಒಟ್ಟಿಗೆ ಎಷ್ಟು ಬಾಕಿ?"), [2250, 7850, 125], {}),
    ("sales_vs_cash", "Example Bicycle Repair", ("My old customer paid today while new jobs were on credit. Explain today's cash.", "पुराने ग्राहक ने आज भुगतान किया और नए काम उधार हुए। नकदी समझाएँ।", "ಹಳೆಯ ಗ್ರಾಹಕ ಇಂದು ಹಣ ನೀಡಿದ; ಹೊಸ ಕೆಲಸ ಸಾಲವಾಗಿದೆ. ನಗದು ವಿವರಿಸಿ."), [7800, 5400, 1250], {}),
    ("affordability", "Fictional Farm Inputs", ("I have a supplier payment soon; can I still purchase more bags?", "आपूर्तिकर्ता भुगतान आने वाला है; क्या और बोरे खरीद सकता हूँ?", "ಸರಬರಾಜುದಾರರಿಗೆ ಶೀಘ್ರ ಪಾವತಿಸಬೇಕು; ಇನ್ನಷ್ಟು ಚೀಲ ಖರೀದಿಸಬಹುದೇ?"), [12000, 8500, 2000, 6000], {}),
    ("allocation", "Sample Computer Parts", ("This ₹850 receipt should clear INV-B. Show that invoice before saving.", "यह ₹850 रसीद INV-B पर लगानी है। बचाने से पहले चालान दिखाएँ।", "ಈ ₹850 ಸ್ವೀಕೃತಿ INV-B ಗೆ ಸೇರಬೇಕು. ಉಳಿಸುವ ಮೊದಲು ಇನ್‌ವಾಯ್ಸ್ ತೋರಿಸಿ."), [5000, 2750, 850, "INV-B"], {}),
    ("discount", "Example Children's Books", ("Would a 5 percent discount leave a positive unit contribution?", "क्या 5 प्रतिशत छूट के बाद प्रति किताब लागत से अधिक बचेगा?", "5 ಶೇಕಡಾ ರಿಯಾಯಿತಿ ನಂತರ ಪ್ರತಿ ಪುಸ್ತಕದ ವೆಚ್ಚಕ್ಕಿಂತ ಹೆಚ್ಚು ಉಳಿಯುತ್ತದೆಯೇ?"), [290, 400, 5], {}),
    ("period_compare", "Fictional Water Seller", ("September was ₹21,000. How did October's ₹28,000 compare?", "सितंबर की बिक्री ₹21,000 थी। अक्टूबर की ₹28,000 से तुलना करें।", "ಸೆಪ್ಟೆಂಬರ್ ಮಾರಾಟ ₹21,000. ಅಕ್ಟೋಬರ್ ₹28,000 ಜೊತೆ ಹೋಲಿಸಿ."), [21000, 28000], {}),
    ("expenses", "Demo Printing Supplies", ("September rent and other recorded expenses were higher; what changed in October?", "सितंबर में दर्ज खर्च अधिक थे; अक्टूबर में क्या बदला?", "ಸೆಪ್ಟೆಂಬರ್‌ನ ದಾಖಲಾದ ವೆಚ್ಚ ಹೆಚ್ಚು; ಅಕ್ಟೋಬರ್‌ನಲ್ಲಿ ಏನು ಬದಲಾಯಿತು?"), [18000, 7600], {}),
    ("profit", "Sample Snack Bar", ("We tracked stock and other expenses. What is the estimated operating result?", "स्टॉक और अन्य खर्च दर्ज किए हैं। अनुमानित परिचालन परिणाम क्या है?", "ಸರಕು ಮತ್ತು ಇತರ ವೆಚ್ಚ ದಾಖಲಿಸಿದ್ದೇವೆ. ಅಂದಾಜು ಕಾರ್ಯಾಚರಣೆಯ ಫಲಿತಾಂಶ ಎಷ್ಟು?"), [40000, 17500, 10500, True], {}),
    ("late_receipts", "Test Paint Dealer", ("Could next week's customer collections prevent a cash shortfall?", "क्या अगले हफ्ते की ग्राहक वसूली से नकदी की कमी टलेगी?", "ಮುಂದಿನ ವಾರದ ಗ್ರಾಹಕರ ವಸೂಲಿ ಹಣದ ಕೊರತೆಯನ್ನು ತಡೆಯಬಹುದೇ?"), [8000, 10000, 14000], {}),
    ("supplier_due", "Fictional Appliance Shop", ("One supplier is a month overdue. Which bill should I inspect first?", "एक आपूर्तिकर्ता का बिल एक महीने से बाकी है। पहले किसे देखूँ?", "ಒಬ್ಬ ಸರಬರಾಜುದಾರರ ಬಿಲ್ ಒಂದು ತಿಂಗಳಿಂದ ಬಾಕಿ ಇದೆ. ಮೊದಲು ಯಾವುದನ್ನು ನೋಡಬೇಕು?"), [1200, 8500, 30, 2], {}),
    ("cash_runway", "Sample Home Decor", ("At ₹2,500 a week in recorded cash spending, how long might ₹10,000 last?", "दर्ज ₹2,500 साप्ताहिक खर्च पर ₹10,000 कितने हफ्ते चलेंगे?", "ದಾಖಲಾದ ವಾರದ ₹2,500 ವೆಚ್ಚದಲ್ಲಿ ₹10,000 ಎಷ್ಟು ವಾರ ಸಾಕು?"), [10000, 2500], {}),
    ("duplicates", "Fictional Fish Stall", ("Two same-day ₹300 sales may be separate buyers; should we remove one?", "एक दिन की दो ₹300 बिक्री अलग खरीदारों की हो सकती हैं; क्या एक हटाएँ?", "ಒಂದೇ ದಿನದ ಎರಡು ₹300 ಮಾರಾಟ ಬೇರೆ ಖರೀದಿದಾರರದ್ದಾಗಿರಬಹುದು; ಒಂದು ಅಳಿಸಬೇಕೇ?"), [300, 300, False], {}),
]
CASES = [item for family_index in range(12) for item in (CASES[family_index*3:family_index*3+3] + [EXTRA_CASES[family_index]])]

REQUIRED = {
    "dues": (), "sales_vs_cash": (), "affordability": ("reserve",),
    "allocation": ("selected_invoice",), "discount": ("unit_cost",),
    "period_compare": (), "expenses": (), "profit": ("cost_of_goods_sold",),
    "late_receipts": ("expected_receipts",), "supplier_due": (),
    "cash_runway": ("cash_balance",), "duplicates": (),
}

CLARIFY = {
    "reserve": ("How much cash should remain as a reserve?", "रिज़र्व में कितनी नकदी रखनी है?", "ಮೀಸಲಿಗೆ ಎಷ್ಟು ಹಣ ಉಳಿಸಬೇಕು?"),
    "selected_invoice": ("Which outstanding invoice should receive this payment: INV-A or INV-B?", "यह भुगतान किस बकाया चालान पर लगाना है: INV-A या INV-B?", "ಈ ಪಾವತಿಯನ್ನು ಯಾವ ಬಾಕಿ ಇನ್‌ವಾಯ್ಸ್‌ಗೆ ಸೇರಿಸಬೇಕು: INV-A ಅಥವಾ INV-B?"),
    "unit_cost": ("What was the recorded purchase cost per unit?", "प्रति वस्तु दर्ज खरीद लागत कितनी थी?", "ಪ್ರತಿ ಘಟಕದ ಖರೀದಿ ವೆಚ್ಚ ಎಷ್ಟು ದಾಖಲಾಗಿದೆ?"),
    "cost_of_goods_sold": ("What was the cost of goods sold, including any opening and closing stock adjustment?", "शुरुआती और अंतिम स्टॉक को ध्यान में रखकर बेचे गए माल की लागत कितनी थी?", "ಆರಂಭಿಕ ಮತ್ತು ಅಂತಿಮ ಸರಕು ಲೆಕ್ಕ ಸೇರಿಸಿ ಮಾರಾಟವಾದ ಸರಕುಗಳ ವೆಚ್ಚ ಎಷ್ಟು?"),
    "expected_receipts": ("How much do you expect customers to pay in this period?", "इस अवधि में ग्राहकों से कितनी वसूली की उम्मीद है?", "ಈ ಅವಧಿಯಲ್ಲಿ ಗ್ರಾಹಕರಿಂದ ಎಷ್ಟು ಹಣ ಬರಬಹುದು?"),
    "cash_balance": ("What is your current available cash balance?", "अभी उपलब्ध नकद शेष कितना है?", "ಈಗ ಲಭ್ಯವಿರುವ ನಗದು ಎಷ್ಟು?"),
}


def d(value):
    if value is None or isinstance(value, bool):
        raise ValueError("missing or invalid amount")
    result = Decimal(str(value))
    if not result.is_finite() or result < 0:
        raise ValueError("negative/nonfinite amount")
    return result


def m(value):
    return str(value.quantize(Decimal("0.01")))


def record(records, ident, kind, amount, **extra):
    item = dict(id=ident, kind=kind, amount_inr=m(d(amount)), **extra)
    records.append(item)
    return item


def evidence(records):
    return [r["id"] for r in records]


def fixture(topic, values, case_id, variant=None):
    """Create source rows; calculations below consume these rows, not fixture values."""
    records = []
    rid = lambda i: f"SYN-{case_id}-{i:02d}"
    if topic == "dues":
        if variant is None: variant=(int(case_id[1:])-1)%4
        if variant == 1:
            record(records, rid(0), "unpaid_invoice", values[0], party="Demo Customer 1", invoice="INV-A", period=PERIOD)
            record(records, rid(1), "unpaid_invoice", values[1], party="Demo Customer 2", invoice="INV-B", period=PERIOD)
            record(records, rid(2), "allocated_customer_receipt", values[2], party="Demo Customer 1", invoice="INV-A", period=PERIOD)
        elif variant != 2:
            for i, amount in enumerate(values):
                record(records, rid(i), "unpaid_invoice", amount, party=f"Demo Customer {i+1}", period=PERIOD)
    elif topic == "sales_vs_cash":
        sales, receipts, outflows = values
        record(records, rid(0), "credit_sale", sales, party="Demo Customer", period=PERIOD)
        record(records, rid(1), "prior_balance_receipt", receipts, party="Demo Customer", period=PERIOD)
        record(records, rid(2), "paid_purchase", outflows, party="Demo Supplier", period=PERIOD)
    elif topic == "affordability":
        cash, commitments, reserve, cost = values
        record(records, rid(0), "verified_cash_snapshot", cash, as_of="2026-10-31")
        record(records, rid(1), "upcoming_payments", commitments, period="2026-11")
        record(records, rid(2), "proposed_purchase", cost, source="owner_quote")
        if reserve is not None: record(records, rid(3), "owner_reserve", reserve, source="owner_assumption")
    elif topic == "allocation":
        inv_a, inv_b, payment, selected = values
        if variant is None: variant=(int(case_id[1:])-1)%4
        customer="Mira" if variant==0 else "Demo Customer"
        record(records, rid(0), "unpaid_invoice", inv_a, invoice="INV-A", party=customer)
        record(records, rid(1), "unpaid_invoice", inv_b, invoice="INV-B", party=customer)
        record(records, rid(2), "proposed_customer_receipt", payment, party=customer, status="unsaved")
        if selected: record(records, rid(3), "selected_invoice", 0, invoice=selected, source="owner_choice")
    elif topic == "discount":
        cost, price, percent = values
        if cost is not None: record(records, rid(0), "unit_cost", cost, source="stock_record")
        record(records, rid(1), "listing_price", price, source="shop_price")
        record(records, rid(2), "proposed_discount_percent", percent, source="owner_request")
    elif topic == "period_compare":
        earlier, later = values
        record(records, rid(0), "sale", earlier, period="2026-09")
        record(records, rid(1), "sale", later, period="2026-10")
    elif topic == "expenses":
        earlier, later = values
        record(records, rid(0), "paid_expense", earlier, period="2026-09", category="Shop costs")
        record(records, rid(1), "paid_expense", later, period="2026-10", category="Shop costs")
    elif topic == "profit":
        sales, cogs, other, complete = values
        record(records, rid(0), "sale", sales, period=PERIOD)
        if cogs is not None: record(records, rid(1), "recorded_cost_of_goods_sold", cogs, period=PERIOD)
        record(records, rid(2), "operating_expense", other, period=PERIOD)
        record(records, rid(3), "record_completeness_flag", int(complete), source="synthetic_assessment")
    elif topic == "late_receipts":
        cash, receipts, due = values
        record(records, rid(0), "verified_cash_snapshot", cash)
        if receipts is not None: record(records, rid(1), "expected_customer_receipts", receipts, source="projection")
        record(records, rid(2), "upcoming_payments", due, period="2026-11")
    elif topic == "supplier_due":
        a, b, days_a, days_b = values
        record(records, rid(0), "supplier_bill", a, supplier="Demo Supplier A", days_overdue=days_a)
        record(records, rid(1), "supplier_bill", b, supplier="Demo Supplier B", days_overdue=days_b)
    elif topic == "cash_runway":
        cash, weekly = values
        if cash is not None: record(records, rid(0), "verified_cash_snapshot", cash)
        record(records, rid(1), "historic_weekly_paid_outflow", weekly, period="recent_four_weeks")
    elif topic == "duplicates":
        a, b, same = values
        record(records, rid(0), "sale", a, party="Demo Customer", date="2026-10-10")
        record(records, rid(1), "sale", b, party="Demo Customer" if same else "Other Customer", date="2026-10-10")
    else: raise ValueError(topic)
    return records


def solve(topic, records):
    """An independently computed read-only tool result with bounded claims."""
    kind = lambda k: [r for r in records if r["kind"] == k]
    amt = lambda k: sum((d(r["amount_inr"]) for r in kind(k)), Decimal(0))
    source = evidence(records)
    result = dict(metrics={}, evidence_ids=source, assumptions=[], limitations=[])
    out = result["metrics"]
    if topic == "dues":
        out["outstanding_total_inr"] = m(amt("unpaid_invoice")-amt("allocated_customer_receipt"))
        result["limitations"].append("Only recorded unpaid invoices are included")
        if not records: result["limitations"].append("No records does not prove customers owe nothing")
    elif topic == "sales_vs_cash":
        out.update(sales_inr=m(amt("credit_sale")), prior_receipts_inr=m(amt("prior_balance_receipt")), cash_movement_inr=m(amt("prior_balance_receipt")-amt("paid_purchase")))
        result["limitations"].append("These records do not establish the full cash balance")
    elif topic == "affordability":
        if not kind("owner_reserve"):
            return dict(action="clarify", missing_field="reserve", available_evidence_ids=source)
        out["headroom_after_purchase_and_reserve_inr"] = m(amt("verified_cash_snapshot")-amt("upcoming_payments")-amt("proposed_purchase")-amt("owner_reserve"))
        result["assumptions"].append("The reserve is an owner supplied assumption")
        result["limitations"].append("No unrecorded commitments or future sales included")
    elif topic == "allocation":
        if not kind("selected_invoice"):
            return dict(action="clarify", missing_field="selected_invoice", available_evidence_ids=source,
                        open_invoices=[dict(invoice=r["invoice"], party=r["party"], outstanding_inr=r["amount_inr"], evidence_id=r["id"]) for r in kind("unpaid_invoice")])
        selection = kind("selected_invoice")[0]["invoice"]
        matches = [r for r in kind("unpaid_invoice") if r["invoice"] == selection]
        if not matches: raise ValueError("invalid invoice selection")
        excess = amt("proposed_customer_receipt") - d(matches[0]["amount_inr"])
        if excess > 0:
            return dict(action="clarify", missing_field="excess_payment_allocation", excess_inr=m(excess), available_evidence_ids=source)
        out.update(selected_invoice=selection, outstanding_before_inr=matches[0]["amount_inr"], outstanding_after_inr=m(d(matches[0]["amount_inr"])-amt("proposed_customer_receipt")))
        result["limitations"].append("Preview only: no payment saved without explicit confirmation")
    elif topic == "discount":
        if not kind("unit_cost"):
            return dict(action="clarify", missing_field="unit_cost", available_evidence_ids=source)
        rate = amt("proposed_discount_percent")
        if rate > 100: raise ValueError("discount exceeds 100%")
        discounted=amt("listing_price")*(Decimal(1)-rate/Decimal(100))
        out.update(discounted_price_inr=m(discounted), contribution_before_other_costs_inr=m(discounted-amt("unit_cost")))
        result["limitations"].append("Excludes other costs and tax effects")
    elif topic in ("period_compare", "expenses"):
        name = "sale" if topic == "period_compare" else "paid_expense"
        old, new = (sum((d(r["amount_inr"]) for r in kind(name) if r["period"] == p), Decimal(0)) for p in ("2026-09", "2026-10"))
        out.update(prior_period_inr=m(old), current_period_inr=m(new), change_inr=m(new-old), percentage_change=(m((new-old)/old*100) if old else None))
        if old == 0: result["limitations"].append("Percentage change is undefined when the comparison period is zero")
    elif topic == "profit":
        if not kind("recorded_cost_of_goods_sold") or amt("record_completeness_flag") != 1:
            return dict(action="clarify", missing_field="complete_cost_and_stock_records", available_evidence_ids=source)
        out["estimated_operating_result_inr"] = m(amt("sale")-amt("recorded_cost_of_goods_sold")-amt("operating_expense"))
        result["limitations"].append("Not a verified accounting or taxable profit figure")
    elif topic == "late_receipts":
        if not kind("expected_customer_receipts"):
            return dict(action="clarify", missing_field="expected_receipts", available_evidence_ids=source)
        out.update(on_time_period_end_inr=m(amt("verified_cash_snapshot")+amt("expected_customer_receipts")-amt("upcoming_payments")), delayed_period_end_inr=m(amt("verified_cash_snapshot")-amt("upcoming_payments")))
        result["limitations"].append("Scenario, not prediction; intra-period timing not modelled")
    elif topic == "supplier_due":
        late = [r for r in kind("supplier_bill") if r["days_overdue"] > 0]
        out["overdue_total_inr"] = m(sum((d(r["amount_inr"]) for r in late),Decimal(0)))
        out["oldest_overdue_supplier"] = max(late,key=lambda r:r["days_overdue"])["supplier"] if late else None
        result["limitations"].append("Priority by days overdue only; terms and disputes not checked")
    elif topic == "cash_runway":
        if not kind("verified_cash_snapshot"):
            return dict(action="clarify", missing_field="cash_balance", available_evidence_ids=source)
        weekly=amt("historic_weekly_paid_outflow")
        out["runway_weeks_at_historic_outflow"] = m(amt("verified_cash_snapshot")/weekly) if weekly else None
        if not weekly: result["limitations"].append("Cannot divide by zero recorded outflow; missing expenses may exist")
        else: result["limitations"].append("Historic outflow is not a forecast")
    elif topic == "duplicates":
        a,b=kind("sale")
        out["possible_duplicate"] = (a["amount_inr"],a["party"],a["date"]) == (b["amount_inr"],b["party"],b["date"])
        result["limitations"].append("Matching fields are only a review flag; never delete automatically")
    else: raise ValueError(topic)
    result["action"]="answer"
    return result


def render(topic, result, language):
    """Factual short draft; localized keys and evidence remain structured."""
    idx=LANGUAGES.index(language)
    if result["action"]=="clarify":
        field=result["missing_field"]
        if field in CLARIFY: return CLARIFY[field][idx]
        return ("I need complete stock and cost records before estimating profit.",
                "मुनाफे का अनुमान लगाने से पहले पूरे स्टॉक और लागत रिकॉर्ड चाहिए।",
                "ಲಾಭ ಅಂದಾಜಿಸಲು ಸಂಪೂರ್ಣ ಸರಕು ಮತ್ತು ವೆಚ್ಚ ದಾಖಲೆಗಳು ಬೇಕು.")[idx] if field=="complete_cost_and_stock_records" else (
                "Please choose how to handle the amount above the selected invoice balance.",
                "कृपया चुने चालान के बकाये से अधिक रकम का उपयोग तय करें।",
                "ಆಯ್ಕೆ ಮಾಡಿದ ಇನ್‌ವಾಯ್ಸ್ ಬಾಕಿಗಿಂತ ಹೆಚ್ಚಿನ ಹಣವನ್ನು ಹೇಗೆ ಬಳಸಬೇಕೆಂದು ತಿಳಿಸಿ.")[idx]
    k=result["metrics"]
    f=lambda key:k.get(key)
    sentences={
        "dues": (f"Recorded outstanding customer dues total ₹{f('outstanding_total_inr')}.",f"दर्ज ग्राहक बकाया कुल ₹{f('outstanding_total_inr')} है।",f"ದಾಖಲಾದ ಗ್ರಾಹಕರ ಒಟ್ಟು ಬಾಕಿ ₹{f('outstanding_total_inr')} ಇದೆ."),
        "sales_vs_cash": (f"Recorded sales were ₹{f('sales_inr')}; ₹{f('prior_receipts_inr')} came from earlier balances. Receipts less these paid purchases changed cash by ₹{f('cash_movement_inr')}.",f"दर्ज बिक्री ₹{f('sales_inr')} थी; ₹{f('prior_receipts_inr')} पुराने बकाये से मिले। इन खरीद भुगतानों के बाद नकदी में ₹{f('cash_movement_inr')} का बदलाव हुआ।",f"ದಾಖಲಾದ ಮಾರಾಟ ₹{f('sales_inr')}; ಹಳೆಯ ಬಾಕಿಯಿಂದ ₹{f('prior_receipts_inr')} ಬಂದಿದೆ. ಈ ಖರೀದಿ ಪಾವತಿಗಳ ನಂತರ ನಗದಿನ ಬದಲಾವಣೆ ₹{f('cash_movement_inr')}."),
        "affordability": (f"After this purchase, recorded commitments and your reserve, calculated cash headroom is ₹{f('headroom_after_purchase_and_reserve_inr')}.",f"खरीद, दर्ज देनदारियों और आपके रिज़र्व के बाद उपलब्ध नकदी ₹{f('headroom_after_purchase_and_reserve_inr')} होगी।",f"ಖರೀದಿ, ದಾಖಲಾದ ಪಾವತಿಗಳು ಮತ್ತು ನಿಮ್ಮ ಮೀಸಲಿನ ನಂತರ ಉಳಿಯುವ ಹಣ ₹{f('headroom_after_purchase_and_reserve_inr')}."),
        "allocation": (f"Invoice {f('selected_invoice')} has ₹{f('outstanding_before_inr')} outstanding; after this proposed payment it would have ₹{f('outstanding_after_inr')}. Review before saving.",f"चालान {f('selected_invoice')} पर ₹{f('outstanding_before_inr')} बकाया है; प्रस्तावित भुगतान के बाद ₹{f('outstanding_after_inr')} रहेगा। बचाने से पहले जाँचें।",f"ಇನ್‌ವಾಯ್ಸ್ {f('selected_invoice')} ಬಾಕಿ ₹{f('outstanding_before_inr')}; ಈ ಉದ್ದೇಶಿತ ಪಾವತಿ ನಂತರ ₹{f('outstanding_after_inr')} ಉಳಿಯುತ್ತದೆ. ಉಳಿಸುವ ಮೊದಲು ಪರಿಶೀಲಿಸಿ."),
        "discount": (f"Discounted price is ₹{f('discounted_price_inr')}; contribution above unit cost is ₹{f('contribution_before_other_costs_inr')} before other costs.",f"छूट के बाद कीमत ₹{f('discounted_price_inr')} और इकाई लागत से ऊपर बचत ₹{f('contribution_before_other_costs_inr')} है, अन्य लागत से पहले।",f"ರಿಯಾಯಿತಿ ಬೆಲೆ ₹{f('discounted_price_inr')}; ಇತರ ವೆಚ್ಚಗಳ ಮೊದಲು ಘಟಕ ವೆಚ್ಚದ ಮೇಲಿನ ಮೊತ್ತ ₹{f('contribution_before_other_costs_inr')}."),
        "period_compare": (f"October sales changed by ₹{f('change_inr')} from September; percentage change is {f('percentage_change') if f('percentage_change') is not None else 'undefined'}.",f"सितंबर से अक्टूबर की बिक्री में ₹{f('change_inr')} का बदलाव है; प्रतिशत बदलाव {f('percentage_change') if f('percentage_change') is not None else 'अपरिभाषित'} है।",f"ಸೆಪ್ಟೆಂಬರ್‌ನಿಂದ ಅಕ್ಟೋಬರ್ ಮಾರಾಟದ ಬದಲಾವಣೆ ₹{f('change_inr')}; ಶೇಕಡಾ ಬದಲಾವಣೆ {f('percentage_change') if f('percentage_change') is not None else 'ವ್ಯಾಖ್ಯಾನಿಸಲಾಗದು'}."),
        "expenses": (f"October recorded expenses changed by ₹{f('change_inr')} from September.",f"सितंबर से अक्टूबर के दर्ज खर्च में ₹{f('change_inr')} का बदलाव हुआ।",f"ಸೆಪ್ಟೆಂಬರ್‌ನಿಂದ ಅಕ್ಟೋಬರ್ ದಾಖಲಾದ ವೆಚ್ಚದ ಬದಲಾವಣೆ ₹{f('change_inr')}."),
        "profit": (f"The estimated operating result from these complete synthetic records is ₹{f('estimated_operating_result_inr')}; other unrecorded items may change it.",f"इन पूर्ण कृत्रिम रिकॉर्ड से अनुमानित परिचालन परिणाम ₹{f('estimated_operating_result_inr')} है; अन्य दर्ज न हुए मद इसे बदल सकते हैं।",f"ಈ ಪೂರ್ಣ ಕೃತಕ ದಾಖಲೆಗಳಿಂದ ಅಂದಾಜು ಕಾರ್ಯಾಚರಣೆಯ ಫಲಿತಾಂಶ ₹{f('estimated_operating_result_inr')}; ದಾಖಲಾಗದ ಅಂಶಗಳಿಂದ ಇದು ಬದಲಾಗಬಹುದು."),
        "late_receipts": (f"Cash at period end is ₹{f('on_time_period_end_inr')} if expected receipts arrive, or ₹{f('delayed_period_end_inr')} if all are delayed.",f"अपेक्षित रकम समय पर आए तो अवधि के अंत में ₹{f('on_time_period_end_inr')} और सब देर से आएँ तो ₹{f('delayed_period_end_inr')} रहेंगे।",f"ನಿರೀಕ್ಷಿತ ಹಣ ಬಂದರೆ ಅವಧಿಯ ಅಂತ್ಯಕ್ಕೆ ₹{f('on_time_period_end_inr')}; ಎಲ್ಲವೂ ತಡವಾದರೆ ₹{f('delayed_period_end_inr')} ಉಳಿಯುತ್ತದೆ."),
        "supplier_due": (f"Recorded overdue supplier bills total ₹{f('overdue_total_inr')}; oldest overdue supplier is {f('oldest_overdue_supplier') or 'none'}.",f"दर्ज अतिदेय आपूर्तिकर्ता बिल कुल ₹{f('overdue_total_inr')} हैं; सबसे पुराना बकाया {f('oldest_overdue_supplier') or 'कोई नहीं'} का है।",f"ದಾಖಲಾದ ಅವಧಿ ಮೀರಿದ ಸರಬರಾಜುದಾರರ ಬಿಲ್ ಒಟ್ಟು ₹{f('overdue_total_inr')}; ಅತಿ ಹಳೆಯ ಬಾಕಿ {f('oldest_overdue_supplier') or 'ಯಾವುದೂ ಇಲ್ಲ'}."),
        "cash_runway": ((f"At recorded weekly outflow, cash covers {f('runway_weeks_at_historic_outflow')} weeks." if f('runway_weeks_at_historic_outflow') is not None else "No weekly outflow was recorded, so cash runway cannot be estimated."),(f"दर्ज साप्ताहिक खर्च के आधार पर नकदी {f('runway_weeks_at_historic_outflow')} हफ्तों के लिए पर्याप्त है।" if f('runway_weeks_at_historic_outflow') is not None else "साप्ताहिक खर्च दर्ज नहीं है, इसलिए नकदी कितने दिन चलेगी इसका अनुमान नहीं लगाया जा सकता।"),(f"ದಾಖಲಾದ ವಾರದ ವೆಚ್ಚದಂತೆ ಹಣ {f('runway_weeks_at_historic_outflow')} ವಾರಗಳಿಗೆ ಸಾಕು." if f('runway_weeks_at_historic_outflow') is not None else "ವಾರದ ವೆಚ್ಚ ದಾಖಲಾಗಿಲ್ಲ, ಆದ್ದರಿಂದ ಹಣ ಎಷ್ಟು ಕಾಲ ಸಾಕಾಗುತ್ತದೆ ಎಂದು ಅಂದಾಜಿಸಲು ಸಾಧ್ಯವಿಲ್ಲ.")),
        "duplicates": (f"These entries {'may' if f('possible_duplicate') else 'do not'} match on date, party and amount. Inspect the original bills before changing anything.",f"ये प्रविष्टियाँ तारीख, ग्राहक और रकम में {'मिलती हैं' if f('possible_duplicate') else 'नहीं मिलतीं'}। बदलाव से पहले मूल बिल देखें।",f"ಈ ದಾಖಲೆಗಳು ದಿನಾಂಕ, ಗ್ರಾಹಕ ಮತ್ತು ಮೊತ್ತದಲ್ಲಿ {'ಹೊಂದಿಕೆಯಾಗುತ್ತವೆ' if f('possible_duplicate') else 'ಹೊಂದಿಕೆಯಾಗುವುದಿಲ್ಲ'}. ಬದಲಾವಣೆಗೂ ಮೊದಲು ಮೂಲ ಬಿಲ್ ಪರಿಶೀಲಿಸಿ."),
    }
    return sentences[topic][idx]


def expanded_cases():
    """Numerically distinct synthetic configurations of the reviewed templates.

    Generated shops and arithmetic are new; the linguistic stems are reused and
    explicitly tagged so a row count is never mistaken for authored dialogue.
    """
    rng=random.Random(RANDOM_SEED)
    entries=[]
    for family_index in range(12):
        for serial in range(GENERATED_PER_FAMILY):
            variant=serial%4
            topic,_,stems,_,_=CASES[family_index*4+variant]
            r=lambda low,high:rng.randint(low,high)
            answer={}
            if topic=="dues":
                values=[r(120,150000),r(120,120000),r(1,30000)]
                if variant==1: values[2]=r(1,values[0])
                if variant==2: values=[0,0,0]
            elif topic=="sales_vs_cash":
                sales=r(3000,240000); receipts=r(200,160000); outflows=r(300,160000)
                if variant==0: outflows=max(outflows,receipts+r(1,18000))
                values=[sales,receipts,outflows]
            elif topic=="affordability":
                cash=r(1500,180000); commitments=r(500,120000); reserve=r(500,40000); cost=r(1500,130000)
                values=[cash,commitments,None if variant==1 else reserve,cost]
                if variant==1: answer={"reserve":reserve}
            elif topic=="allocation":
                a,b=r(400,60000),r(400,60000)
                payment=r(1,a) if variant in (0,1) else (a+r(1,8000) if variant==2 else r(1,b))
                values=[a,b,payment,None if variant==0 else ("INV-B" if variant==3 else "INV-A")]
                if variant==0: answer={"selected_invoice":"INV-A"}
            elif topic=="discount":
                cost,price=r(100,15000),r(150,20000)
                rate=(10,15,25,5)[variant]
                values=[None if variant==1 else cost,price,rate]
                if variant==1: answer={"unit_cost":cost}
            elif topic=="period_compare":
                values=[0 if variant==2 else r(400,240000),r(400,240000)]
            elif topic=="expenses":
                old,new=r(500,120000),r(500,120000)
                if variant==0: new=old+r(100,80000)
                if variant==1 or variant==3: old=new+r(100,80000)
                if variant==2: new=old
                values=[old,new]
            elif topic=="profit":
                cogs=r(400,130000)
                values=[r(700,180000),None if variant==1 else cogs,r(100,60000),variant!=1]
                # Cost alone cannot close an incomplete ledger; remain in clarify.
            elif topic=="late_receipts":
                expected=r(300,150000)
                values=[r(300,100000),None if variant==1 else expected,r(500,150000)]
                if variant==1: answer={"expected_receipts":expected}
            elif topic=="supplier_due":
                a,b=r(400,80000),r(400,80000)
                values=[a,b,0 if variant==1 else (30 if variant==3 else r(1,60)),0 if variant==1 else r(1,20)]
            elif topic=="cash_runway":
                balance=r(500,150000)
                weekly=0 if variant==2 else r(100,45000)
                values=[None if variant==1 else balance,weekly]
                if variant==1: answer={"cash_balance":balance}
            elif topic=="duplicates":
                a=300 if variant==3 else r(100,30000)
                b=a+r(1,4000) if variant==2 else a
                values=[a,b,variant in (0,2)]
            else: raise AssertionError(topic)
            substitutions={}
            if topic=="affordability": substitutions={"₹18,000":f"₹{values[3]:,}","₹16,000":f"₹{values[3]:,}"}
            if topic=="allocation": substitutions={"₹2,000":f"₹{values[2]:,}","₹1,200":f"₹{values[2]:,}","₹850":f"₹{values[2]:,}"}
            if topic=="period_compare": substitutions={"₹21,000":f"₹{values[0]:,}","₹28,000":f"₹{values[1]:,}"}
            if topic=="cash_runway" and variant==3: substitutions={"₹2,500":f"₹{values[1]:,}","₹10,000":f"₹{values[0]:,}"}
            question=[]
            for stem in stems:
                for original,replacement in substitutions.items(): stem=stem.replace(original,replacement)
                question.append(stem)
            shop=f"Synthetic {topic.replace('_',' ').title()} Shop {family_index*GENERATED_PER_FAMILY+serial+1:04d}"
            entries.append((topic,shop,tuple(question),values,answer,variant))
    return entries


def build(include_generated=True):
    output=[]
    # Within each family, two stems train, one validates and one tests.
    all_cases=[(*case,index%4) for index,case in enumerate(CASES)]
    if include_generated: all_cases+=expanded_cases()
    for index,(topic,shop,questions,values,answer,position) in enumerate(all_cases):
        split=("train","train","validation","test")[position]
        case_id=f"R{index+1:05d}"
        initial=fixture(topic,values,case_id,variant=position)
        expected_first=solve(topic,initial)
        completed=initial
        has_followup = expected_first["action"]=="clarify" and expected_first["missing_field"] in answer
        if has_followup:
            completed=list(initial)
            missing=expected_first["missing_field"]
            extra_id=f"SYN-{case_id}-FOLLOWUP"
            extra_kind={"reserve":"owner_reserve","selected_invoice":"selected_invoice", "unit_cost":"unit_cost", "cost_of_goods_sold":"recorded_cost_of_goods_sold", "expected_receipts":"expected_customer_receipts", "cash_balance":"verified_cash_snapshot"}[missing]
            field={"invoice":answer[missing]} if missing=="selected_invoice" else {}
            record(completed,extra_id,extra_kind,0 if missing=="selected_invoice" else answer[missing],source="owner_follow_up",**field)
        final=solve(topic,completed)
        for language,question in zip(LANGUAGES,questions):
            if index>=len(CASES):
                question=(f"For {shop}: {question}",f"{shop} के लिए: {question}",f"{shop}ಗಾಗಿ: {question}")[LANGUAGES.index(language)]
            turns=[dict(role="user",text=question),dict(role="assistant",text=render(topic,expected_first,language),action=expected_first["action"])]
            if has_followup:
                missing=expected_first['missing_field']
                labels={
                    'reserve':('Reserve','रिज़र्व','ಮೀಸಲು'),
                    'selected_invoice':('Invoice','चालान','ಇನ್‌ವಾಯ್ಸ್'),
                    'unit_cost':('Unit cost','इकाई लागत','ಘಟಕ ವೆಚ್ಚ'),
                    'expected_receipts':('Expected receipts','अपेक्षित वसूली','ನಿರೀಕ್ಷಿತ ವಸೂಲಿ'),
                    'cash_balance':('Available cash','उपलब्ध नकदी','ಲಭ್ಯ ನಗದು'),
                }
                reply=f"{labels[missing][LANGUAGES.index(language)]}: {answer[missing]}"
                turns.extend([dict(role="user",text=reply,provenance="owner_supplied_assumption"),
                              dict(role="assistant",text=render(topic,final,language),action=final["action"])])
            trace=[dict(stage="initial",call={"name":"read_only_"+topic,"record_ids":evidence(initial)},result=expected_first)]
            if expected_first != final:
                trace.append(dict(stage="after_follow_up",call={"name":"read_only_"+topic,"record_ids":evidence(completed)},result=final))
            row=dict(id=f"{case_id}-{language}",scenario_group=case_id,family=topic,shop=shop,
                     split=split,language=language,synthetic=True,review_status="draft",
                     source="authored_seed" if index<len(CASES) else "generated_from_authored_template",
                     template_id=f"{topic}-{position}",as_of="2026-10-31",
                     initial_records=initial,transactions_and_facts=completed,initial_record_ids=evidence(initial),
                     tool_name="read_only_"+topic,tool_inputs={"account_scope":"CURRENT_AUTHENTICATED_ACCOUNT","period":PERIOD},
                     tool_trace=trace,tool_results=[expected_first,final] if expected_first!=final else [final],turns=turns,
                     final_answer=final,limitations=final.get("limitations",[]))
            output.append(row)
    return output


def validate(rows):
    assert len(CASES)==48 and len(rows) in (48*len(LANGUAGES),(48+12*GENERATED_PER_FAMILY)*len(LANGUAGES))
    ids={r["id"] for r in rows}; assert len(ids)==len(rows)
    groups={}
    for row in rows:
        groups.setdefault(row["scenario_group"],set()).add(row["split"])
        assert row["review_status"]=="draft" and row["tool_name"].startswith("read_only_")
        assert row["final_answer"]==solve(row["family"],row["transactions_and_facts"])
        source={r["id"] for r in row["transactions_and_facts"]}
        assert row["tool_results"][0]==solve(row["family"],row["initial_records"])
        assert set(row["initial_record_ids"])=={r["id"] for r in row["initial_records"]}
        assert set(row["final_answer"].get("evidence_ids",row["final_answer"].get("available_evidence_ids",[]))) <= source
        assert all(t["role"] in ("assistant","user") for t in row["turns"])
    assert all(len(s)==1 for s in groups.values())
    for topic in REQUIRED:
        assert all(any(r["family"]==topic and r["split"]==split for r in rows) for split in ("train","validation","test"))
    assert sum(len(r["turns"])==4 for r in rows)>0


def write(destination: Path):
    destination.mkdir(parents=True,exist_ok=True)
    rows=build(); validate(rows)
    hashes={}; counts={}
    for split in ("train","validation","test"):
        selected=[r for r in rows if r["split"]==split]
        path=destination/f"{split}.jsonl"
        path.write_text(''.join(json.dumps(r,ensure_ascii=False,separators=(',',':'))+'\n' for r in selected),encoding="utf-8")
        hashes[path.name]=hashlib.sha256(path.read_bytes()).hexdigest(); counts[split]=len(selected)
    index=destination/"scenario_index.csv"
    with index.open("w",encoding="utf-8",newline="") as handle:
        writer=csv.DictWriter(handle,fieldnames=("scenario_group","family","shop","split","question_en","initial_action","final_action","metrics","follow_up_turns"))
        writer.writeheader()
        for row in rows:
            if row["language"]!="en": continue
            writer.writerow(dict(scenario_group=row["scenario_group"],family=row["family"],shop=row["shop"],split=row["split"],question_en=row["turns"][0]["text"],
                                 initial_action=row["tool_results"][0]["action"],final_action=row["final_answer"]["action"],
                                 metrics=json.dumps(row["final_answer"].get("metrics",{})),follow_up_turns=len(row["turns"])-2))
    hashes[index.name]=hashlib.sha256(index.read_bytes()).hexdigest()
    manifest=dict(name="FinCopilot synthetic retail advisor dataset",version="0.2.0",seed=RANDOM_SEED,
        license_status="No third-party examples incorporated; owner must decide redistribution terms",
        provenance="Entirely fictional manual cases and deterministic Python calculations; no application database read",
        review_status="draft",language_review="pending human English, Hindi, Kannada review",
        accounting_review="pending independent accounting review",languages=list(LANGUAGES),
        unique_scenarios=len(rows)//len(LANGUAGES),authored_scenarios=48,
        generated_numeric_scenarios=len(rows)//len(LANGUAGES)-48,authored_question_stems=48,
        scenario_families=len(REQUIRED),rows=len(rows),rows_by_split=counts,
        multi_turn_rows=sum(len(r["turns"])>2 for r in rows),sha256=hashes,
        caveats=["Only 48 question stems are authored; 1800 generated situations reuse those stems with varied amounts and synthetic records. Row count does not equal independent authored dialogues.",
                 "Two stems per family train, one validates and one tests; this does not measure novel-family generalisation.",
                 "Amounts and situations are fictional; labels and translations need review before production training.",
                 "Some records are summary/snapshot fixtures, not complete historical ledgers.",
                 "Read-only action traces are structured examples, not a measured model capability."])
    (destination/"manifest.json").write_text(json.dumps(manifest,ensure_ascii=False,indent=2)+'\n',encoding="utf-8")
    return manifest


if __name__=="__main__":
    root=Path(__file__).resolve().parent
    print(json.dumps(write(root/"data"),indent=2,ensure_ascii=False))

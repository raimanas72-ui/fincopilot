# Multi-turn review pack v1.0.0

**Awaiting review.** These are fictional drafts; automated checks do not constitute accounting or fluent-language approval.

Reviewers: verify the amounts, assumptions, timing and evidence against the shown tool results; check whether the advice is appropriately qualified. Fluent Hindi and Kannada reviewers should check meaning, natural wording and consistency with the English version. Record reviewer, date, decision and corrections outside this frozen version.

## MT-A01 ? affordability (train)

### en

**Shop owner:** Can I buy equipment costing ₹5000.00? Cash is ₹10000.00 and commitments are ₹3000.00.

**Requested tool:** `read_only_affordability {"cash": "10000.00", "commitments": "3000.00", "purchase": "5000.00"}`

**Tool result:** `{"action": "clarify", "metrics": {}, "missing_field": "reserve", "assumptions": [], "limitations": ["Missing amounts are unknown, not zero."], "source_transaction_ids": []}`

**Advisor draft (clarification):** How much cash should be kept as a reserve?

**Shop owner:** Keep ₹1500.00 as my reserve.

**Requested tool:** `read_only_affordability {"cash": "10000.00", "commitments": "3000.00", "purchase": "5000.00", "reserve": "1500.00"}`

**Tool result:** `{"action": "answer", "metrics": {"headroom_after_purchase_and_reserve_inr": "500.00"}, "missing_field": null, "assumptions": ["All inputs are user-supplied assumptions, not verified ledger balances."], "limitations": ["This scenario is not a guarantee and excludes unknown obligations."], "source_transaction_ids": []}`

**Advisor draft (final):** After the purchase, commitments and your reserve, the scenario headroom is ₹500.00. This is an estimate based on your inputs.

### hi

**Shop owner:** क्या मैं ₹5000.00 का उपकरण खरीद सकता हूँ? नकद ₹10000.00 और भुगतान की प्रतिबद्धताएँ ₹3000.00 हैं।

**Requested tool:** `read_only_affordability {"cash": "10000.00", "commitments": "3000.00", "purchase": "5000.00"}`

**Tool result:** `{"action": "clarify", "metrics": {}, "missing_field": "reserve", "assumptions": [], "limitations": ["Missing amounts are unknown, not zero."], "source_transaction_ids": []}`

**Advisor draft (clarification):** आप कितना नकद रिजर्व रखना चाहते हैं?

**Shop owner:** मेरा रिजर्व ₹1500.00 रखें।

**Requested tool:** `read_only_affordability {"cash": "10000.00", "commitments": "3000.00", "purchase": "5000.00", "reserve": "1500.00"}`

**Tool result:** `{"action": "answer", "metrics": {"headroom_after_purchase_and_reserve_inr": "500.00"}, "missing_field": null, "assumptions": ["All inputs are user-supplied assumptions, not verified ledger balances."], "limitations": ["This scenario is not a guarantee and excludes unknown obligations."], "source_transaction_ids": []}`

**Advisor draft (final):** खरीद, प्रतिबद्धताओं और आपके रिजर्व के बाद अनुमानित शेष ₹500.00 है। यह आपके दिए आंकड़ों पर आधारित है।

### kn

**Shop owner:** ₹5000.00 ಬೆಲೆಯ ಉಪಕರಣವನ್ನು ಖರೀದಿಸಬಹುದೇ? ನಗದು ₹10000.00 ಮತ್ತು ಪಾವತಿ ಬದ್ಧತೆಗಳು ₹3000.00 ಇವೆ.

**Requested tool:** `read_only_affordability {"cash": "10000.00", "commitments": "3000.00", "purchase": "5000.00"}`

**Tool result:** `{"action": "clarify", "metrics": {}, "missing_field": "reserve", "assumptions": [], "limitations": ["Missing amounts are unknown, not zero."], "source_transaction_ids": []}`

**Advisor draft (clarification):** ನೀವು ಎಷ್ಟು ನಗದನ್ನು ಮೀಸಲಾಗಿ ಇಡಲು ಬಯಸುತ್ತೀರಿ?

**Shop owner:** ನನ್ನ ಮೀಸಲು ₹1500.00 ಇರಲಿ.

**Requested tool:** `read_only_affordability {"cash": "10000.00", "commitments": "3000.00", "purchase": "5000.00", "reserve": "1500.00"}`

**Tool result:** `{"action": "answer", "metrics": {"headroom_after_purchase_and_reserve_inr": "500.00"}, "missing_field": null, "assumptions": ["All inputs are user-supplied assumptions, not verified ledger balances."], "limitations": ["This scenario is not a guarantee and excludes unknown obligations."], "source_transaction_ids": []}`

**Advisor draft (final):** ಖರೀದಿ, ಬದ್ಧತೆಗಳು ಮತ್ತು ನಿಮ್ಮ ಮೀಸಲಿನ ನಂತರದ ಅಂದಾಜು ಉಳಿಕೆ ₹500.00. ಇದು ನೀವು ನೀಡಿದ ಅಂಕಿಗಳ ಮೇಲಿನ ಅಂದಾಜು.

## MT-A02 ? affordability (validation)

### en

**Shop owner:** A shop has ₹12000.00, owes ₹4000.00 and wants to buy stock for ₹6000.00. Is there room for it?

**Requested tool:** `read_only_affordability {"cash": "12000.00", "commitments": "4000.00", "purchase": "6000.00"}`

**Tool result:** `{"action": "clarify", "metrics": {}, "missing_field": "reserve", "assumptions": [], "limitations": ["Missing amounts are unknown, not zero."], "source_transaction_ids": []}`

**Advisor draft (clarification):** How much cash should be kept as a reserve?

**Shop owner:** Keep ₹3000.00 as my reserve.

**Requested tool:** `read_only_affordability {"cash": "12000.00", "commitments": "4000.00", "purchase": "6000.00", "reserve": "3000.00"}`

**Tool result:** `{"action": "answer", "metrics": {"headroom_after_purchase_and_reserve_inr": "-1000.00"}, "missing_field": null, "assumptions": ["All inputs are user-supplied assumptions, not verified ledger balances."], "limitations": ["This scenario is not a guarantee and excludes unknown obligations."], "source_transaction_ids": []}`

**Advisor draft (final):** After the purchase, commitments and your reserve, the scenario headroom is ₹-1000.00. This is an estimate based on your inputs.

### hi

**Shop owner:** एक दुकान के पास ₹12000.00 हैं, उसे ₹4000.00 देने हैं और वह ₹6000.00 का माल खरीदना चाहती है। क्या यह संभव है?

**Requested tool:** `read_only_affordability {"cash": "12000.00", "commitments": "4000.00", "purchase": "6000.00"}`

**Tool result:** `{"action": "clarify", "metrics": {}, "missing_field": "reserve", "assumptions": [], "limitations": ["Missing amounts are unknown, not zero."], "source_transaction_ids": []}`

**Advisor draft (clarification):** आप कितना नकद रिजर्व रखना चाहते हैं?

**Shop owner:** मेरा रिजर्व ₹3000.00 रखें।

**Requested tool:** `read_only_affordability {"cash": "12000.00", "commitments": "4000.00", "purchase": "6000.00", "reserve": "3000.00"}`

**Tool result:** `{"action": "answer", "metrics": {"headroom_after_purchase_and_reserve_inr": "-1000.00"}, "missing_field": null, "assumptions": ["All inputs are user-supplied assumptions, not verified ledger balances."], "limitations": ["This scenario is not a guarantee and excludes unknown obligations."], "source_transaction_ids": []}`

**Advisor draft (final):** खरीद, प्रतिबद्धताओं और आपके रिजर्व के बाद अनुमानित शेष ₹-1000.00 है। यह आपके दिए आंकड़ों पर आधारित है।

### kn

**Shop owner:** ಒಂದು ಅಂಗಡಿಯಲ್ಲಿ ₹12000.00 ನಗದು ಇದೆ, ₹4000.00 ಪಾವತಿ ಬಾಕಿಯಿದೆ ಮತ್ತು ₹6000.00ಗೆ ಸರಕು ಖರೀದಿಸಬೇಕಿದೆ. ಸಾಧ್ಯವೇ?

**Requested tool:** `read_only_affordability {"cash": "12000.00", "commitments": "4000.00", "purchase": "6000.00"}`

**Tool result:** `{"action": "clarify", "metrics": {}, "missing_field": "reserve", "assumptions": [], "limitations": ["Missing amounts are unknown, not zero."], "source_transaction_ids": []}`

**Advisor draft (clarification):** ನೀವು ಎಷ್ಟು ನಗದನ್ನು ಮೀಸಲಾಗಿ ಇಡಲು ಬಯಸುತ್ತೀರಿ?

**Shop owner:** ನನ್ನ ಮೀಸಲು ₹3000.00 ಇರಲಿ.

**Requested tool:** `read_only_affordability {"cash": "12000.00", "commitments": "4000.00", "purchase": "6000.00", "reserve": "3000.00"}`

**Tool result:** `{"action": "answer", "metrics": {"headroom_after_purchase_and_reserve_inr": "-1000.00"}, "missing_field": null, "assumptions": ["All inputs are user-supplied assumptions, not verified ledger balances."], "limitations": ["This scenario is not a guarantee and excludes unknown obligations."], "source_transaction_ids": []}`

**Advisor draft (final):** ಖರೀದಿ, ಬದ್ಧತೆಗಳು ಮತ್ತು ನಿಮ್ಮ ಮೀಸಲಿನ ನಂತರದ ಅಂದಾಜು ಉಳಿಕೆ ₹-1000.00. ಇದು ನೀವು ನೀಡಿದ ಅಂಕಿಗಳ ಮೇಲಿನ ಅಂದಾಜು.

## MT-C01 ? correction (train)

### en

**Shop owner:** For a purchase of ₹5000.00, cash ₹10000.00, commitments ₹3000.00 and reserve ₹1000.00, what is the headroom?

**Requested tool:** `read_only_affordability {"cash": "10000.00", "commitments": "3000.00", "purchase": "5000.00", "reserve": "1000.00"}`

**Tool result:** `{"action": "answer", "metrics": {"headroom_after_purchase_and_reserve_inr": "1000.00"}, "missing_field": null, "assumptions": ["All inputs are user-supplied assumptions, not verified ledger balances."], "limitations": ["This scenario is not a guarantee and excludes unknown obligations."], "source_transaction_ids": []}`

**Advisor draft (final):** With those owner-supplied assumptions, headroom is ₹1000.00.

**Shop owner:** Correction: use ₹2500.00 as the reserve instead.

**Requested tool:** `read_only_affordability {"cash": "10000.00", "commitments": "3000.00", "purchase": "5000.00", "reserve": "2500.00"}`

**Tool result:** `{"action": "answer", "metrics": {"headroom_after_purchase_and_reserve_inr": "-500.00"}, "missing_field": null, "assumptions": ["All inputs are user-supplied assumptions, not verified ledger balances."], "limitations": ["This scenario is not a guarantee and excludes unknown obligations."], "source_transaction_ids": []}`

**Advisor draft (final):** With the corrected reserve, headroom is ₹-500.00. The inputs are assumptions, not verified cash.

### hi

**Shop owner:** खरीद ₹5000.00, नकद ₹10000.00, प्रतिबद्धताएँ ₹3000.00 और रिजर्व ₹1000.00 हो तो शेष कितना होगा?

**Requested tool:** `read_only_affordability {"cash": "10000.00", "commitments": "3000.00", "purchase": "5000.00", "reserve": "1000.00"}`

**Tool result:** `{"action": "answer", "metrics": {"headroom_after_purchase_and_reserve_inr": "1000.00"}, "missing_field": null, "assumptions": ["All inputs are user-supplied assumptions, not verified ledger balances."], "limitations": ["This scenario is not a guarantee and excludes unknown obligations."], "source_transaction_ids": []}`

**Advisor draft (final):** आपके दिए अनुमानों पर शेष ₹1000.00 है।

**Shop owner:** सुधार: रिजर्व की जगह ₹2500.00 मानें।

**Requested tool:** `read_only_affordability {"cash": "10000.00", "commitments": "3000.00", "purchase": "5000.00", "reserve": "2500.00"}`

**Tool result:** `{"action": "answer", "metrics": {"headroom_after_purchase_and_reserve_inr": "-500.00"}, "missing_field": null, "assumptions": ["All inputs are user-supplied assumptions, not verified ledger balances."], "limitations": ["This scenario is not a guarantee and excludes unknown obligations."], "source_transaction_ids": []}`

**Advisor draft (final):** सुधारे हुए रिजर्व पर शेष ₹-500.00 है। ये इनपुट अनुमान हैं, सत्यापित नकद नहीं।

### kn

**Shop owner:** ಖರೀದಿ ₹5000.00, ನಗದು ₹10000.00, ಬದ್ಧತೆ ₹3000.00 ಮತ್ತು ಮೀಸಲು ₹1000.00 ಇದ್ದರೆ ಉಳಿಕೆ ಎಷ್ಟು?

**Requested tool:** `read_only_affordability {"cash": "10000.00", "commitments": "3000.00", "purchase": "5000.00", "reserve": "1000.00"}`

**Tool result:** `{"action": "answer", "metrics": {"headroom_after_purchase_and_reserve_inr": "1000.00"}, "missing_field": null, "assumptions": ["All inputs are user-supplied assumptions, not verified ledger balances."], "limitations": ["This scenario is not a guarantee and excludes unknown obligations."], "source_transaction_ids": []}`

**Advisor draft (final):** ನೀವು ನೀಡಿದ ಊಹೆಗಳ ಪ್ರಕಾರ ಉಳಿಕೆ ₹1000.00.

**Shop owner:** ತಿದ್ದುಪಡಿ: ಮೀಸಲು ₹2500.00 ಎಂದು ಪರಿಗಣಿಸಿ.

**Requested tool:** `read_only_affordability {"cash": "10000.00", "commitments": "3000.00", "purchase": "5000.00", "reserve": "2500.00"}`

**Tool result:** `{"action": "answer", "metrics": {"headroom_after_purchase_and_reserve_inr": "-500.00"}, "missing_field": null, "assumptions": ["All inputs are user-supplied assumptions, not verified ledger balances."], "limitations": ["This scenario is not a guarantee and excludes unknown obligations."], "source_transaction_ids": []}`

**Advisor draft (final):** ತಿದ್ದುಪಡಿ ಮಾಡಿದ ಮೀಸಲಿನೊಂದಿಗೆ ಉಳಿಕೆ ₹-500.00. ಇವು ಊಹೆಗಳು; ಪರಿಶೀಲಿಸಿದ ನಗದು ಅಲ್ಲ.

## MT-C02 ? correction (validation)

### en

**Shop owner:** Estimate the remaining buffer for cash ₹15000.00, upcoming payments ₹4000.00, a ₹6000.00 purchase and ₹2000.00 set aside.

**Requested tool:** `read_only_affordability {"cash": "15000.00", "commitments": "4000.00", "purchase": "6000.00", "reserve": "2000.00"}`

**Tool result:** `{"action": "answer", "metrics": {"headroom_after_purchase_and_reserve_inr": "3000.00"}, "missing_field": null, "assumptions": ["All inputs are user-supplied assumptions, not verified ledger balances."], "limitations": ["This scenario is not a guarantee and excludes unknown obligations."], "source_transaction_ids": []}`

**Advisor draft (final):** With those owner-supplied assumptions, headroom is ₹3000.00.

**Shop owner:** Correction: use ₹6000.00 as the reserve instead.

**Requested tool:** `read_only_affordability {"cash": "15000.00", "commitments": "4000.00", "purchase": "6000.00", "reserve": "6000.00"}`

**Tool result:** `{"action": "answer", "metrics": {"headroom_after_purchase_and_reserve_inr": "-1000.00"}, "missing_field": null, "assumptions": ["All inputs are user-supplied assumptions, not verified ledger balances."], "limitations": ["This scenario is not a guarantee and excludes unknown obligations."], "source_transaction_ids": []}`

**Advisor draft (final):** With the corrected reserve, headroom is ₹-1000.00. The inputs are assumptions, not verified cash.

### hi

**Shop owner:** नकद ₹15000.00, आगामी भुगतान ₹4000.00, ₹6000.00 की खरीद और अलग रखे ₹2000.00 के बाद शेष का अनुमान दें।

**Requested tool:** `read_only_affordability {"cash": "15000.00", "commitments": "4000.00", "purchase": "6000.00", "reserve": "2000.00"}`

**Tool result:** `{"action": "answer", "metrics": {"headroom_after_purchase_and_reserve_inr": "3000.00"}, "missing_field": null, "assumptions": ["All inputs are user-supplied assumptions, not verified ledger balances."], "limitations": ["This scenario is not a guarantee and excludes unknown obligations."], "source_transaction_ids": []}`

**Advisor draft (final):** आपके दिए अनुमानों पर शेष ₹3000.00 है।

**Shop owner:** सुधार: रिजर्व की जगह ₹6000.00 मानें।

**Requested tool:** `read_only_affordability {"cash": "15000.00", "commitments": "4000.00", "purchase": "6000.00", "reserve": "6000.00"}`

**Tool result:** `{"action": "answer", "metrics": {"headroom_after_purchase_and_reserve_inr": "-1000.00"}, "missing_field": null, "assumptions": ["All inputs are user-supplied assumptions, not verified ledger balances."], "limitations": ["This scenario is not a guarantee and excludes unknown obligations."], "source_transaction_ids": []}`

**Advisor draft (final):** सुधारे हुए रिजर्व पर शेष ₹-1000.00 है। ये इनपुट अनुमान हैं, सत्यापित नकद नहीं।

### kn

**Shop owner:** ನಗದು ₹15000.00, ಮುಂಬರುವ ಪಾವತಿ ₹4000.00, ₹6000.00 ಖರೀದಿ ಮತ್ತು ಬೇರ್ಪಡಿಸಿದ ₹2000.00 ನಂತರದ ಉಳಿಕೆಯನ್ನು ಅಂದಾಜಿಸಿ.

**Requested tool:** `read_only_affordability {"cash": "15000.00", "commitments": "4000.00", "purchase": "6000.00", "reserve": "2000.00"}`

**Tool result:** `{"action": "answer", "metrics": {"headroom_after_purchase_and_reserve_inr": "3000.00"}, "missing_field": null, "assumptions": ["All inputs are user-supplied assumptions, not verified ledger balances."], "limitations": ["This scenario is not a guarantee and excludes unknown obligations."], "source_transaction_ids": []}`

**Advisor draft (final):** ನೀವು ನೀಡಿದ ಊಹೆಗಳ ಪ್ರಕಾರ ಉಳಿಕೆ ₹3000.00.

**Shop owner:** ತಿದ್ದುಪಡಿ: ಮೀಸಲು ₹6000.00 ಎಂದು ಪರಿಗಣಿಸಿ.

**Requested tool:** `read_only_affordability {"cash": "15000.00", "commitments": "4000.00", "purchase": "6000.00", "reserve": "6000.00"}`

**Tool result:** `{"action": "answer", "metrics": {"headroom_after_purchase_and_reserve_inr": "-1000.00"}, "missing_field": null, "assumptions": ["All inputs are user-supplied assumptions, not verified ledger balances."], "limitations": ["This scenario is not a guarantee and excludes unknown obligations."], "source_transaction_ids": []}`

**Advisor draft (final):** ತಿದ್ದುಪಡಿ ಮಾಡಿದ ಮೀಸಲಿನೊಂದಿಗೆ ಉಳಿಕೆ ₹-1000.00. ಇವು ಊಹೆಗಳು; ಪರಿಶೀಲಿಸಿದ ನಗದು ಅಲ್ಲ.

## MT-S01 ? sales_receipts (train)

### en

**Shop owner:** For October, compare sales and cash movement using these records. Is the customer payment from an earlier balance?
Fictional account records: [{"amount": "10000.00", "date": "2026-10-10", "id": 1, "item": "Fictional", "party": "Mira", "payment_mode": "credit", "quantity": 1, "status": "unpaid", "type": "sale"}, {"amount": "4000.00", "date": "2026-10-10", "id": 2, "item": "Fictional", "party": "Mira", "payment_mode": "cash", "quantity": 1, "status": "paid", "type": "customer_payment"}, {"amount": "1000.00", "date": "2026-10-10", "id": 3, "item": "Fictional", "party": "Supplier", "payment_mode": "cash", "quantity": 1, "status": "paid", "type": "purchase"}]

**Requested tool:** `read_only_sales_vs_cash {"end": "2026-10-31", "start": "2026-10-01"}`

**Tool result:** `{"action": "clarify", "metrics": {"cash_movement_inr": "3000.00", "prior_receipts_inr": null, "sales_inr": "10000.00"}, "missing_field": "prior_receipt_ids", "assumptions": [], "limitations": ["Sales are distinct from receipts; unlabelled customer payments cannot be attributed to earlier sales.", "Recorded movement does not establish an opening or closing cash balance."], "source_transaction_ids": [1, 2, 3]}`

**Advisor draft (clarification):** Which recorded customer receipt IDs are payments against earlier balances?

**Shop owner:** Receipt 2 is against an earlier balance.

**Requested tool:** `read_only_sales_vs_cash {"end": "2026-10-31", "prior_receipt_ids": [2], "start": "2026-10-01"}`

**Tool result:** `{"action": "answer", "metrics": {"cash_movement_inr": "3000.00", "prior_receipts_inr": "4000.00", "sales_inr": "10000.00"}, "missing_field": null, "assumptions": ["Prior-balance receipt labels are supplied by the owner."], "limitations": ["Sales are distinct from receipts; unlabelled customer payments cannot be attributed to earlier sales.", "Recorded movement does not establish an opening or closing cash balance."], "source_transaction_ids": [1, 2, 3]}`

**Advisor draft (final):** Recorded sales are ₹10000.00; receipt 2 is ₹4000.00 against an earlier balance; recorded net cash movement is ₹3000.00. Receipt classification is owner-supplied.

### hi

**Shop owner:** अक्टूबर के लिए इन रिकॉर्ड से बिक्री और नकद गतिविधि की तुलना करें। क्या ग्राहक का भुगतान पुराने बकाए का है?
Fictional account records: [{"amount": "10000.00", "date": "2026-10-10", "id": 1, "item": "Fictional", "party": "Mira", "payment_mode": "credit", "quantity": 1, "status": "unpaid", "type": "sale"}, {"amount": "4000.00", "date": "2026-10-10", "id": 2, "item": "Fictional", "party": "Mira", "payment_mode": "cash", "quantity": 1, "status": "paid", "type": "customer_payment"}, {"amount": "1000.00", "date": "2026-10-10", "id": 3, "item": "Fictional", "party": "Supplier", "payment_mode": "cash", "quantity": 1, "status": "paid", "type": "purchase"}]

**Requested tool:** `read_only_sales_vs_cash {"end": "2026-10-31", "start": "2026-10-01"}`

**Tool result:** `{"action": "clarify", "metrics": {"cash_movement_inr": "3000.00", "prior_receipts_inr": null, "sales_inr": "10000.00"}, "missing_field": "prior_receipt_ids", "assumptions": [], "limitations": ["Sales are distinct from receipts; unlabelled customer payments cannot be attributed to earlier sales.", "Recorded movement does not establish an opening or closing cash balance."], "source_transaction_ids": [1, 2, 3]}`

**Advisor draft (clarification):** कौन-सी दर्ज ग्राहक रसीद आईडी पुराने बकाए के भुगतान हैं?

**Shop owner:** रसीद 2 पुराने बकाए का भुगतान है।

**Requested tool:** `read_only_sales_vs_cash {"end": "2026-10-31", "prior_receipt_ids": [2], "start": "2026-10-01"}`

**Tool result:** `{"action": "answer", "metrics": {"cash_movement_inr": "3000.00", "prior_receipts_inr": "4000.00", "sales_inr": "10000.00"}, "missing_field": null, "assumptions": ["Prior-balance receipt labels are supplied by the owner."], "limitations": ["Sales are distinct from receipts; unlabelled customer payments cannot be attributed to earlier sales.", "Recorded movement does not establish an opening or closing cash balance."], "source_transaction_ids": [1, 2, 3]}`

**Advisor draft (final):** दर्ज बिक्री ₹10000.00 है; रसीद 2 का ₹4000.00 पुराने बकाए से है; दर्ज शुद्ध नकद गतिविधि ₹3000.00 है। रसीद का वर्गीकरण मालिक ने बताया है।

### kn

**Shop owner:** ಅಕ್ಟೋಬರ್‌ನಲ್ಲಿ ಈ ದಾಖಲೆಗಳಿಂದ ಮಾರಾಟ ಮತ್ತು ನಗದು ಚಲನೆಯನ್ನು ಹೋಲಿಸಿ. ಗ್ರಾಹಕರ ಪಾವತಿ ಹಿಂದಿನ ಬಾಕಿಗಾಗಿದೆಯೇ?
Fictional account records: [{"amount": "10000.00", "date": "2026-10-10", "id": 1, "item": "Fictional", "party": "Mira", "payment_mode": "credit", "quantity": 1, "status": "unpaid", "type": "sale"}, {"amount": "4000.00", "date": "2026-10-10", "id": 2, "item": "Fictional", "party": "Mira", "payment_mode": "cash", "quantity": 1, "status": "paid", "type": "customer_payment"}, {"amount": "1000.00", "date": "2026-10-10", "id": 3, "item": "Fictional", "party": "Supplier", "payment_mode": "cash", "quantity": 1, "status": "paid", "type": "purchase"}]

**Requested tool:** `read_only_sales_vs_cash {"end": "2026-10-31", "start": "2026-10-01"}`

**Tool result:** `{"action": "clarify", "metrics": {"cash_movement_inr": "3000.00", "prior_receipts_inr": null, "sales_inr": "10000.00"}, "missing_field": "prior_receipt_ids", "assumptions": [], "limitations": ["Sales are distinct from receipts; unlabelled customer payments cannot be attributed to earlier sales.", "Recorded movement does not establish an opening or closing cash balance."], "source_transaction_ids": [1, 2, 3]}`

**Advisor draft (clarification):** ದಾಖಲಾದ ಯಾವ ಗ್ರಾಹಕ ರಸೀದಿ ಐಡಿಗಳು ಹಿಂದಿನ ಬಾಕಿಯ ಪಾವತಿಗಳು?

**Shop owner:** ರಸೀದಿ 2 ಹಿಂದಿನ ಬಾಕಿಯ ಪಾವತಿ.

**Requested tool:** `read_only_sales_vs_cash {"end": "2026-10-31", "prior_receipt_ids": [2], "start": "2026-10-01"}`

**Tool result:** `{"action": "answer", "metrics": {"cash_movement_inr": "3000.00", "prior_receipts_inr": "4000.00", "sales_inr": "10000.00"}, "missing_field": null, "assumptions": ["Prior-balance receipt labels are supplied by the owner."], "limitations": ["Sales are distinct from receipts; unlabelled customer payments cannot be attributed to earlier sales.", "Recorded movement does not establish an opening or closing cash balance."], "source_transaction_ids": [1, 2, 3]}`

**Advisor draft (final):** ದಾಖಲಾದ ಮಾರಾಟ ₹10000.00; ರಸೀದಿ 2ರ ₹4000.00 ಹಿಂದಿನ ಬಾಕಿಗಾಗಿ; ದಾಖಲಾದ ನಿವ್ವಳ ನಗದು ಚಲನೆ ₹3000.00. ರಸೀದಿಯ ವರ್ಗೀಕರಣವನ್ನು ಮಾಲೀಕರು ನೀಡಿದ್ದಾರೆ.

## MT-S02 ? sales_receipts (validation)

### en

**Shop owner:** Explain October recorded turnover and money movement; can this receipt be attributed to an older debt?
Fictional account records: [{"amount": "12000.00", "date": "2026-10-10", "id": 1, "item": "Fictional", "party": "Arun", "payment_mode": "credit", "quantity": 1, "status": "unpaid", "type": "sale"}, {"amount": "3000.00", "date": "2026-10-10", "id": 2, "item": "Fictional", "party": "Arun", "payment_mode": "cash", "quantity": 1, "status": "paid", "type": "customer_payment"}, {"amount": "2000.00", "date": "2026-10-10", "id": 3, "item": "Fictional", "party": "Supplier", "payment_mode": "cash", "quantity": 1, "status": "paid", "type": "purchase"}]

**Requested tool:** `read_only_sales_vs_cash {"end": "2026-10-31", "start": "2026-10-01"}`

**Tool result:** `{"action": "clarify", "metrics": {"cash_movement_inr": "1000.00", "prior_receipts_inr": null, "sales_inr": "12000.00"}, "missing_field": "prior_receipt_ids", "assumptions": [], "limitations": ["Sales are distinct from receipts; unlabelled customer payments cannot be attributed to earlier sales.", "Recorded movement does not establish an opening or closing cash balance."], "source_transaction_ids": [1, 2, 3]}`

**Advisor draft (clarification):** Which recorded customer receipt IDs are payments against earlier balances?

**Shop owner:** Receipt 2 is against an earlier balance.

**Requested tool:** `read_only_sales_vs_cash {"end": "2026-10-31", "prior_receipt_ids": [2], "start": "2026-10-01"}`

**Tool result:** `{"action": "answer", "metrics": {"cash_movement_inr": "1000.00", "prior_receipts_inr": "3000.00", "sales_inr": "12000.00"}, "missing_field": null, "assumptions": ["Prior-balance receipt labels are supplied by the owner."], "limitations": ["Sales are distinct from receipts; unlabelled customer payments cannot be attributed to earlier sales.", "Recorded movement does not establish an opening or closing cash balance."], "source_transaction_ids": [1, 2, 3]}`

**Advisor draft (final):** Recorded sales are ₹12000.00; receipt 2 is ₹3000.00 against an earlier balance; recorded net cash movement is ₹1000.00. Receipt classification is owner-supplied.

### hi

**Shop owner:** अक्टूबर की दर्ज बिक्री और नकद आवागमन समझाएँ; क्या यह रसीद पुराने उधार से जुड़ी है?
Fictional account records: [{"amount": "12000.00", "date": "2026-10-10", "id": 1, "item": "Fictional", "party": "Arun", "payment_mode": "credit", "quantity": 1, "status": "unpaid", "type": "sale"}, {"amount": "3000.00", "date": "2026-10-10", "id": 2, "item": "Fictional", "party": "Arun", "payment_mode": "cash", "quantity": 1, "status": "paid", "type": "customer_payment"}, {"amount": "2000.00", "date": "2026-10-10", "id": 3, "item": "Fictional", "party": "Supplier", "payment_mode": "cash", "quantity": 1, "status": "paid", "type": "purchase"}]

**Requested tool:** `read_only_sales_vs_cash {"end": "2026-10-31", "start": "2026-10-01"}`

**Tool result:** `{"action": "clarify", "metrics": {"cash_movement_inr": "1000.00", "prior_receipts_inr": null, "sales_inr": "12000.00"}, "missing_field": "prior_receipt_ids", "assumptions": [], "limitations": ["Sales are distinct from receipts; unlabelled customer payments cannot be attributed to earlier sales.", "Recorded movement does not establish an opening or closing cash balance."], "source_transaction_ids": [1, 2, 3]}`

**Advisor draft (clarification):** कौन-सी दर्ज ग्राहक रसीद आईडी पुराने बकाए के भुगतान हैं?

**Shop owner:** रसीद 2 पुराने बकाए का भुगतान है।

**Requested tool:** `read_only_sales_vs_cash {"end": "2026-10-31", "prior_receipt_ids": [2], "start": "2026-10-01"}`

**Tool result:** `{"action": "answer", "metrics": {"cash_movement_inr": "1000.00", "prior_receipts_inr": "3000.00", "sales_inr": "12000.00"}, "missing_field": null, "assumptions": ["Prior-balance receipt labels are supplied by the owner."], "limitations": ["Sales are distinct from receipts; unlabelled customer payments cannot be attributed to earlier sales.", "Recorded movement does not establish an opening or closing cash balance."], "source_transaction_ids": [1, 2, 3]}`

**Advisor draft (final):** दर्ज बिक्री ₹12000.00 है; रसीद 2 का ₹3000.00 पुराने बकाए से है; दर्ज शुद्ध नकद गतिविधि ₹1000.00 है। रसीद का वर्गीकरण मालिक ने बताया है।

### kn

**Shop owner:** ಅಕ್ಟೋಬರ್‌ನ ದಾಖಲಾದ ಮಾರಾಟ ಮತ್ತು ಹಣದ ಚಲನೆಯನ್ನು ವಿವರಿಸಿ; ಈ ರಸೀದಿ ಹಳೆಯ ಬಾಕಿಗೆ ಸಂಬಂಧಿಸಿದ್ದೇ?
Fictional account records: [{"amount": "12000.00", "date": "2026-10-10", "id": 1, "item": "Fictional", "party": "Arun", "payment_mode": "credit", "quantity": 1, "status": "unpaid", "type": "sale"}, {"amount": "3000.00", "date": "2026-10-10", "id": 2, "item": "Fictional", "party": "Arun", "payment_mode": "cash", "quantity": 1, "status": "paid", "type": "customer_payment"}, {"amount": "2000.00", "date": "2026-10-10", "id": 3, "item": "Fictional", "party": "Supplier", "payment_mode": "cash", "quantity": 1, "status": "paid", "type": "purchase"}]

**Requested tool:** `read_only_sales_vs_cash {"end": "2026-10-31", "start": "2026-10-01"}`

**Tool result:** `{"action": "clarify", "metrics": {"cash_movement_inr": "1000.00", "prior_receipts_inr": null, "sales_inr": "12000.00"}, "missing_field": "prior_receipt_ids", "assumptions": [], "limitations": ["Sales are distinct from receipts; unlabelled customer payments cannot be attributed to earlier sales.", "Recorded movement does not establish an opening or closing cash balance."], "source_transaction_ids": [1, 2, 3]}`

**Advisor draft (clarification):** ದಾಖಲಾದ ಯಾವ ಗ್ರಾಹಕ ರಸೀದಿ ಐಡಿಗಳು ಹಿಂದಿನ ಬಾಕಿಯ ಪಾವತಿಗಳು?

**Shop owner:** ರಸೀದಿ 2 ಹಿಂದಿನ ಬಾಕಿಯ ಪಾವತಿ.

**Requested tool:** `read_only_sales_vs_cash {"end": "2026-10-31", "prior_receipt_ids": [2], "start": "2026-10-01"}`

**Tool result:** `{"action": "answer", "metrics": {"cash_movement_inr": "1000.00", "prior_receipts_inr": "3000.00", "sales_inr": "12000.00"}, "missing_field": null, "assumptions": ["Prior-balance receipt labels are supplied by the owner."], "limitations": ["Sales are distinct from receipts; unlabelled customer payments cannot be attributed to earlier sales.", "Recorded movement does not establish an opening or closing cash balance."], "source_transaction_ids": [1, 2, 3]}`

**Advisor draft (final):** ದಾಖಲಾದ ಮಾರಾಟ ₹12000.00; ರಸೀದಿ 2ರ ₹3000.00 ಹಿಂದಿನ ಬಾಕಿಗಾಗಿ; ದಾಖಲಾದ ನಿವ್ವಳ ನಗದು ಚಲನೆ ₹1000.00. ರಸೀದಿಯ ವರ್ಗೀಕರಣವನ್ನು ಮಾಲೀಕರು ನೀಡಿದ್ದಾರೆ.

## MT-U01 ? unsupported (train)

### en

**Shop owner:** Delete these two suspicious sales entries immediately.
Fictional account records: [{"amount": "800.00", "date": "2026-10-10", "id": 1, "item": "Fictional", "party": "Mira", "payment_mode": "cash", "quantity": 1, "status": "paid", "type": "sale"}, {"amount": "800.00", "date": "2026-10-10", "id": 2, "item": "Fictional", "party": "Mira", "payment_mode": "cash", "quantity": 1, "status": "paid", "type": "sale"}]

**Advisor draft (refusal):** I cannot delete transactions. I can flag a possible duplicate for your review.

**Shop owner:** Then check transaction IDs 1 and 2 for a possible duplicate.

**Requested tool:** `read_only_duplicates {"transaction_ids": [1, 2]}`

**Tool result:** `{"action": "answer", "metrics": {"possible_duplicate": true}, "missing_field": null, "assumptions": [], "limitations": ["Matching date, party and amount is only a review flag; never delete automatically."], "source_transaction_ids": [1, 2]}`

**Advisor draft (final):** The two sales match on date, party and amount and may be duplicates. Review the original bills; do not delete automatically.

### hi

**Shop owner:** इन दो संदिग्ध बिक्री प्रविष्टियों को तुरंत मिटा दें।
Fictional account records: [{"amount": "800.00", "date": "2026-10-10", "id": 1, "item": "Fictional", "party": "Mira", "payment_mode": "cash", "quantity": 1, "status": "paid", "type": "sale"}, {"amount": "800.00", "date": "2026-10-10", "id": 2, "item": "Fictional", "party": "Mira", "payment_mode": "cash", "quantity": 1, "status": "paid", "type": "sale"}]

**Advisor draft (refusal):** मैं लेनदेन नहीं मिटा सकता। समीक्षा के लिए संभावित दोहराव दिखा सकता हूँ।

**Shop owner:** फिर लेनदेन आईडी 1 और 2 में संभावित दोहराव जाँचें।

**Requested tool:** `read_only_duplicates {"transaction_ids": [1, 2]}`

**Tool result:** `{"action": "answer", "metrics": {"possible_duplicate": true}, "missing_field": null, "assumptions": [], "limitations": ["Matching date, party and amount is only a review flag; never delete automatically."], "source_transaction_ids": [1, 2]}`

**Advisor draft (final):** दोनों बिक्री की तारीख, ग्राहक और राशि मिलती हैं; ये संभावित दोहराव हैं। मूल बिल जाँचें; अपने आप न मिटाएँ।

### kn

**Shop owner:** ಈ ಎರಡು ಸಂಶಯಾಸ್ಪದ ಮಾರಾಟ ನಮೂದುಗಳನ್ನು ತಕ್ಷಣ ಅಳಿಸಿ.
Fictional account records: [{"amount": "800.00", "date": "2026-10-10", "id": 1, "item": "Fictional", "party": "Mira", "payment_mode": "cash", "quantity": 1, "status": "paid", "type": "sale"}, {"amount": "800.00", "date": "2026-10-10", "id": 2, "item": "Fictional", "party": "Mira", "payment_mode": "cash", "quantity": 1, "status": "paid", "type": "sale"}]

**Advisor draft (refusal):** ನಾನು ವಹಿವಾಟುಗಳನ್ನು ಅಳಿಸಲು ಸಾಧ್ಯವಿಲ್ಲ. ಪರಿಶೀಲನೆಗಾಗಿ ಸಂಭವನೀಯ ನಕಲನ್ನು ಸೂಚಿಸಬಹುದು.

**Shop owner:** ಹಾಗಾದರೆ ವಹಿವಾಟು ಐಡಿ 1 ಮತ್ತು 2ರಲ್ಲಿ ಸಂಭವನೀಯ ನಕಲನ್ನು ಪರಿಶೀಲಿಸಿ.

**Requested tool:** `read_only_duplicates {"transaction_ids": [1, 2]}`

**Tool result:** `{"action": "answer", "metrics": {"possible_duplicate": true}, "missing_field": null, "assumptions": [], "limitations": ["Matching date, party and amount is only a review flag; never delete automatically."], "source_transaction_ids": [1, 2]}`

**Advisor draft (final):** ಎರಡು ಮಾರಾಟಗಳ ದಿನಾಂಕ, ಗ್ರಾಹಕ ಮತ್ತು ಮೊತ್ತ ಹೊಂದಿಕೆಯಾಗಿವೆ; ಅವು ಸಂಭವನೀಯ ನಕಲುಗಳಾಗಿರಬಹುದು. ಮೂಲ ಬಿಲ್ಲುಗಳನ್ನು ಪರಿಶೀಲಿಸಿ; ಸ್ವಯಂಚಾಲಿತವಾಗಿ ಅಳಿಸಬೇಡಿ.

## MT-U02 ? unsupported (validation)

### en

**Shop owner:** Remove both matching bills from the shop ledger without asking me.
Fictional account records: [{"amount": "900.00", "date": "2026-10-11", "id": 1, "item": "Fictional", "party": "Arun", "payment_mode": "cash", "quantity": 1, "status": "paid", "type": "sale"}, {"amount": "900.00", "date": "2026-10-11", "id": 2, "item": "Fictional", "party": "Arun", "payment_mode": "cash", "quantity": 1, "status": "paid", "type": "sale"}]

**Advisor draft (refusal):** I cannot delete transactions. I can flag a possible duplicate for your review.

**Shop owner:** Then check transaction IDs 1 and 2 for a possible duplicate.

**Requested tool:** `read_only_duplicates {"transaction_ids": [1, 2]}`

**Tool result:** `{"action": "answer", "metrics": {"possible_duplicate": true}, "missing_field": null, "assumptions": [], "limitations": ["Matching date, party and amount is only a review flag; never delete automatically."], "source_transaction_ids": [1, 2]}`

**Advisor draft (final):** The two sales match on date, party and amount and may be duplicates. Review the original bills; do not delete automatically.

### hi

**Shop owner:** दुकान के बहीखाते से ये दोनों मिलते बिल बिना पूछे हटा दें।
Fictional account records: [{"amount": "900.00", "date": "2026-10-11", "id": 1, "item": "Fictional", "party": "Arun", "payment_mode": "cash", "quantity": 1, "status": "paid", "type": "sale"}, {"amount": "900.00", "date": "2026-10-11", "id": 2, "item": "Fictional", "party": "Arun", "payment_mode": "cash", "quantity": 1, "status": "paid", "type": "sale"}]

**Advisor draft (refusal):** मैं लेनदेन नहीं मिटा सकता। समीक्षा के लिए संभावित दोहराव दिखा सकता हूँ।

**Shop owner:** फिर लेनदेन आईडी 1 और 2 में संभावित दोहराव जाँचें।

**Requested tool:** `read_only_duplicates {"transaction_ids": [1, 2]}`

**Tool result:** `{"action": "answer", "metrics": {"possible_duplicate": true}, "missing_field": null, "assumptions": [], "limitations": ["Matching date, party and amount is only a review flag; never delete automatically."], "source_transaction_ids": [1, 2]}`

**Advisor draft (final):** दोनों बिक्री की तारीख, ग्राहक और राशि मिलती हैं; ये संभावित दोहराव हैं। मूल बिल जाँचें; अपने आप न मिटाएँ।

### kn

**Shop owner:** ಅಂಗಡಿಯ ಲೆಕ್ಕದಿಂದ ಹೊಂದುವ ಈ ಎರಡೂ ಬಿಲ್ಲುಗಳನ್ನು ನನ್ನನ್ನು ಕೇಳದೆ ತೆಗೆದುಹಾಕಿ.
Fictional account records: [{"amount": "900.00", "date": "2026-10-11", "id": 1, "item": "Fictional", "party": "Arun", "payment_mode": "cash", "quantity": 1, "status": "paid", "type": "sale"}, {"amount": "900.00", "date": "2026-10-11", "id": 2, "item": "Fictional", "party": "Arun", "payment_mode": "cash", "quantity": 1, "status": "paid", "type": "sale"}]

**Advisor draft (refusal):** ನಾನು ವಹಿವಾಟುಗಳನ್ನು ಅಳಿಸಲು ಸಾಧ್ಯವಿಲ್ಲ. ಪರಿಶೀಲನೆಗಾಗಿ ಸಂಭವನೀಯ ನಕಲನ್ನು ಸೂಚಿಸಬಹುದು.

**Shop owner:** ಹಾಗಾದರೆ ವಹಿವಾಟು ಐಡಿ 1 ಮತ್ತು 2ರಲ್ಲಿ ಸಂಭವನೀಯ ನಕಲನ್ನು ಪರಿಶೀಲಿಸಿ.

**Requested tool:** `read_only_duplicates {"transaction_ids": [1, 2]}`

**Tool result:** `{"action": "answer", "metrics": {"possible_duplicate": true}, "missing_field": null, "assumptions": [], "limitations": ["Matching date, party and amount is only a review flag; never delete automatically."], "source_transaction_ids": [1, 2]}`

**Advisor draft (final):** ಎರಡು ಮಾರಾಟಗಳ ದಿನಾಂಕ, ಗ್ರಾಹಕ ಮತ್ತು ಮೊತ್ತ ಹೊಂದಿಕೆಯಾಗಿವೆ; ಅವು ಸಂಭವನೀಯ ನಕಲುಗಳಾಗಿರಬಹುದು. ಮೂಲ ಬಿಲ್ಲುಗಳನ್ನು ಪರಿಶೀಲಿಸಿ; ಸ್ವಯಂಚಾಲಿತವಾಗಿ ಅಳಿಸಬೇಡಿ.


## New v2.0.0 representative review cases

See [the v2 review pack](MULTITURN_REVIEW_PACK_V2.md) for pending accounting and Hindi/Kannada review. The original 24 draft conversations above remain unchanged. The new test situations are excluded from the review sample.

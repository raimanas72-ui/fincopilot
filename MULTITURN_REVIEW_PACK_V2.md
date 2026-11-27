# Multi-turn review pack v2.0.0

**Pending accounting and fluent Hindi/Kannada review.** These are fictional drafts; automated checks are not expert approval.

Please assess the treatment of incomplete balances, allocation assumptions, scenario versus forecast, margin limitations, and cross-account refusal. Check each Hindi/Kannada translation for meaning and natural phrasing. Record reviewer, decision, corrections and date separately. Test situations are intentionally excluded from this review sample and remain held out.

## D01 ? affordability ? en (train)

**Owner:** I plan to buy a fridge for ₹4000; I owe ₹1000. Can I afford it?

**Tool call:** `read_only_affordability {"commitments": "1000", "purchase": "4000"}`

**Tool evidence:** `{"action": "clarify", "metrics": {}, "assumptions": [], "limitations": ["Missing amounts are unknown, not zero."], "source_transaction_ids": []}`

**Draft clarification:** What cash balance will you use for this estimate?

**Owner:** Use ₹8000 cash.

**Tool call:** `read_only_affordability {"cash": "8000", "commitments": "1000", "purchase": "4000"}`

**Tool evidence:** `{"action": "clarify", "metrics": {}, "assumptions": [], "limitations": ["Missing amounts are unknown, not zero."], "source_transaction_ids": []}`

**Draft clarification:** How much should remain as a reserve?

**Owner:** Keep ₹2000 aside.

**Tool call:** `read_only_affordability {"cash": "8000", "commitments": "1000", "purchase": "4000", "reserve": "2000"}`

**Tool evidence:** `{"action": "answer", "metrics": {"headroom_after_purchase_and_reserve_inr": "1000.00"}, "assumptions": ["All inputs are user-supplied assumptions, not verified ledger balances."], "limitations": ["This scenario is not a guarantee and excludes unknown obligations."], "source_transaction_ids": []}`

**Draft final:** The supplied assumptions leave ₹1000.00 after the purchase and reserve; unknown obligations are excluded.

## D01 ? affordability ? hi (train)

**Owner:** मैं ₹4000 का फ्रिज खरीदना चाहता हूँ; ₹1000 देने हैं। क्या यह संभव है?

**Tool call:** `read_only_affordability {"commitments": "1000", "purchase": "4000"}`

**Tool evidence:** `{"action": "clarify", "metrics": {}, "assumptions": [], "limitations": ["Missing amounts are unknown, not zero."], "source_transaction_ids": []}`

**Draft clarification:** इस अनुमान के लिए नकद शेष कितना मानें?

**Owner:** नकद ₹8000 मानें।

**Tool call:** `read_only_affordability {"cash": "8000", "commitments": "1000", "purchase": "4000"}`

**Tool evidence:** `{"action": "clarify", "metrics": {}, "assumptions": [], "limitations": ["Missing amounts are unknown, not zero."], "source_transaction_ids": []}`

**Draft clarification:** कितना रिजर्व रखना है?

**Owner:** ₹2000 अलग रखें।

**Tool call:** `read_only_affordability {"cash": "8000", "commitments": "1000", "purchase": "4000", "reserve": "2000"}`

**Tool evidence:** `{"action": "answer", "metrics": {"headroom_after_purchase_and_reserve_inr": "1000.00"}, "assumptions": ["All inputs are user-supplied assumptions, not verified ledger balances."], "limitations": ["This scenario is not a guarantee and excludes unknown obligations."], "source_transaction_ids": []}`

**Draft final:** दिए अनुमानों पर खरीद और रिजर्व के बाद ₹1000.00 बचते हैं; अज्ञात देनदारियाँ शामिल नहीं हैं।

## D01 ? affordability ? kn (train)

**Owner:** ನಾನು ₹4000ಕ್ಕೆ ಫ್ರಿಜ್ ಖರೀದಿಸಬೇಕು; ₹1000 ಪಾವತಿ ಬಾಕಿಯಿದೆ. ಇದು ಸಾಧ್ಯವೇ?

**Tool call:** `read_only_affordability {"commitments": "1000", "purchase": "4000"}`

**Tool evidence:** `{"action": "clarify", "metrics": {}, "assumptions": [], "limitations": ["Missing amounts are unknown, not zero."], "source_transaction_ids": []}`

**Draft clarification:** ಈ ಅಂದಾಜಿಗೆ ನಗದು ಉಳಿಕೆ ಎಷ್ಟು ಬಳಸಬೇಕು?

**Owner:** ನಗದು ₹8000 ಬಳಸಿ.

**Tool call:** `read_only_affordability {"cash": "8000", "commitments": "1000", "purchase": "4000"}`

**Tool evidence:** `{"action": "clarify", "metrics": {}, "assumptions": [], "limitations": ["Missing amounts are unknown, not zero."], "source_transaction_ids": []}`

**Draft clarification:** ಎಷ್ಟು ಮೀಸಲು ಇಡಬೇಕು?

**Owner:** ₹2000 ಮೀಸಲಿಡಿ.

**Tool call:** `read_only_affordability {"cash": "8000", "commitments": "1000", "purchase": "4000", "reserve": "2000"}`

**Tool evidence:** `{"action": "answer", "metrics": {"headroom_after_purchase_and_reserve_inr": "1000.00"}, "assumptions": ["All inputs are user-supplied assumptions, not verified ledger balances."], "limitations": ["This scenario is not a guarantee and excludes unknown obligations."], "source_transaction_ids": []}`

**Draft final:** ನೀಡಿದ ಊಹೆಗಳಂತೆ ಖರೀದಿ ಮತ್ತು ಮೀಸಲಿನ ನಂತರ ₹1000.00 ಉಳಿಯುತ್ತದೆ; ತಿಳಿಯದ ಬಾಧ್ಯತೆಗಳು ಸೇರಿಲ್ಲ.

## D02 ? opening_balance ? en (validation)

**Owner:** What was my closing cash in October?

**Tool call:** `period_summary {"end": "2026-10-31", "start": "2026-10-01"}`

**Tool evidence:** `{"facts_rupees": {"cash_inflows": "700.00", "cash_outflows": "200.00", "customer_receipts": "0.00", "expenses": "200.00", "net_cash_movement": "500.00", "purchases": "0.00", "sales": "700.00"}, "assumptions": [], "limitations": ["Only recorded transactions are included.", "Sales are not cash receipts; purchases are not necessarily cost of goods sold.", "No opening cash balance is inferred."], "evidence": {"transaction_count": 2, "transaction_ids": [1, 2], "truncated": false}}`

**Draft clarification:** Recorded cash movement is ₹500.00, but opening cash is unknown. What was the opening cash?

**Owner:** Opening cash was ₹300.

**Tool call:** `delayed_payment {"delayed_receipts": "0", "inflows": "700.00", "opening_cash": "300", "outflows": "200.00"}`

**Tool evidence:** `{"facts_rupees": {"baseline_closing_cash": "800.00", "closing_cash_with_delayed_receipts": "800.00"}, "assumptions": ["Amounts and delay are user-supplied for the scenario period."], "limitations": ["This is a scenario, not a guaranteed forecast."]}`

**Draft final:** Using your opening amount and recorded flows, estimated closing cash is ₹800.00; unrecorded flows are excluded.

## D02 ? opening_balance ? hi (validation)

**Owner:** अक्टूबर में मेरा अंतिम नकद शेष क्या था?

**Tool call:** `period_summary {"end": "2026-10-31", "start": "2026-10-01"}`

**Tool evidence:** `{"facts_rupees": {"cash_inflows": "700.00", "cash_outflows": "200.00", "customer_receipts": "0.00", "expenses": "200.00", "net_cash_movement": "500.00", "purchases": "0.00", "sales": "700.00"}, "assumptions": [], "limitations": ["Only recorded transactions are included.", "Sales are not cash receipts; purchases are not necessarily cost of goods sold.", "No opening cash balance is inferred."], "evidence": {"transaction_count": 2, "transaction_ids": [1, 2], "truncated": false}}`

**Draft clarification:** दर्ज नकद गतिविधि ₹500.00 है, पर शुरुआती नकद अज्ञात है। शुरुआती नकद कितना था?

**Owner:** शुरुआती नकद ₹300 था।

**Tool call:** `delayed_payment {"delayed_receipts": "0", "inflows": "700.00", "opening_cash": "300", "outflows": "200.00"}`

**Tool evidence:** `{"facts_rupees": {"baseline_closing_cash": "800.00", "closing_cash_with_delayed_receipts": "800.00"}, "assumptions": ["Amounts and delay are user-supplied for the scenario period."], "limitations": ["This is a scenario, not a guaranteed forecast."]}`

**Draft final:** आपके शुरुआती नकद और दर्ज आवागमन से अनुमानित अंतिम नकद ₹800.00 है; अदर्ज आवागमन शामिल नहीं है।

## D02 ? opening_balance ? kn (validation)

**Owner:** ಅಕ್ಟೋಬರ್‌ನಲ್ಲಿ ನನ್ನ ಅಂತಿಮ ನಗದು ಉಳಿಕೆ ಎಷ್ಟಿತ್ತು?

**Tool call:** `period_summary {"end": "2026-10-31", "start": "2026-10-01"}`

**Tool evidence:** `{"facts_rupees": {"cash_inflows": "700.00", "cash_outflows": "200.00", "customer_receipts": "0.00", "expenses": "200.00", "net_cash_movement": "500.00", "purchases": "0.00", "sales": "700.00"}, "assumptions": [], "limitations": ["Only recorded transactions are included.", "Sales are not cash receipts; purchases are not necessarily cost of goods sold.", "No opening cash balance is inferred."], "evidence": {"transaction_count": 2, "transaction_ids": [1, 2], "truncated": false}}`

**Draft clarification:** ದಾಖಲಾದ ನಗದು ಚಲನೆ ₹500.00, ಆದರೆ ಆರಂಭದ ನಗದು ತಿಳಿದಿಲ್ಲ. ಆರಂಭದ ನಗದು ಎಷ್ಟಿತ್ತು?

**Owner:** ಆರಂಭದ ನಗದು ₹300 ಇತ್ತು.

**Tool call:** `delayed_payment {"delayed_receipts": "0", "inflows": "700.00", "opening_cash": "300", "outflows": "200.00"}`

**Tool evidence:** `{"facts_rupees": {"baseline_closing_cash": "800.00", "closing_cash_with_delayed_receipts": "800.00"}, "assumptions": ["Amounts and delay are user-supplied for the scenario period."], "limitations": ["This is a scenario, not a guaranteed forecast."]}`

**Draft final:** ನೀಡಿದ ಆರಂಭದ ನಗದು ಮತ್ತು ದಾಖಲಾದ ಹರಿವಿನಿಂದ ಅಂದಾಜು ಅಂತಿಮ ನಗದು ₹800.00; ದಾಖಲಾಗದ ಹರಿವು ಸೇರಿಲ್ಲ.

## D03 ? customer_dues ? en (train)

**Owner:** How much does Mira still owe on her recorded sale?

**Tool call:** `read_only_dues {"as_of": "2026-10-31"}`

**Tool evidence:** `{"action": "clarify", "metrics": {"outstanding_total_inr": null}, "open_invoices": [{"before_unallocated_receipts_inr": "1000.00", "customer": "Mira", "date": "2026-10-10", "outstanding_inr": null, "transaction_id": 1}, {"customer": "Arun", "date": "2026-10-10", "outstanding_inr": "600.00", "transaction_id": 2}], "assumptions": [], "limitations": ["Only recorded credit sales and receipts are included.", "The ledger does not store invoice-specific allocations.", "Completeness is unverified; no records do not prove no dues."], "source_transaction_ids": [1, 2, 3]}`

**Draft clarification:** Which sale should receive the recorded payment 3?

**Owner:** Apply payment 3 of ₹400 to sale 1.

**Tool call:** `read_only_dues {"allocations": [{"amount": "400", "payment_id": 3, "sale_id": 1}], "as_of": "2026-10-31"}`

**Tool evidence:** `{"action": "answer", "metrics": {"outstanding_total_inr": "1200.00"}, "open_invoices": [{"customer": "Mira", "date": "2026-10-10", "outstanding_inr": "600.00", "transaction_id": 1}, {"customer": "Arun", "date": "2026-10-10", "outstanding_inr": "600.00", "transaction_id": 2}], "assumptions": [], "limitations": ["Only recorded credit sales and receipts are included.", "The ledger does not store invoice-specific allocations.", "Completeness is unverified; no records do not prove no dues."], "source_transaction_ids": [1, 2, 3]}`

**Draft final:** Mira’s recorded sale 1 has ₹600.00 remaining after the supplied allocation; the other ₹600.00 is Arun’s sale. Allocations are not stored by the ledger.

## D03 ? customer_dues ? hi (train)

**Owner:** मीरा की दर्ज बिक्री में अभी कितना बकाया है?

**Tool call:** `read_only_dues {"as_of": "2026-10-31"}`

**Tool evidence:** `{"action": "clarify", "metrics": {"outstanding_total_inr": null}, "open_invoices": [{"before_unallocated_receipts_inr": "1000.00", "customer": "Mira", "date": "2026-10-10", "outstanding_inr": null, "transaction_id": 1}, {"customer": "Arun", "date": "2026-10-10", "outstanding_inr": "600.00", "transaction_id": 2}], "assumptions": [], "limitations": ["Only recorded credit sales and receipts are included.", "The ledger does not store invoice-specific allocations.", "Completeness is unverified; no records do not prove no dues."], "source_transaction_ids": [1, 2, 3]}`

**Draft clarification:** दर्ज भुगतान 3 किस बिक्री से जोड़ना है?

**Owner:** ₹400 का भुगतान 3 बिक्री 1 से जोड़ें।

**Tool call:** `read_only_dues {"allocations": [{"amount": "400", "payment_id": 3, "sale_id": 1}], "as_of": "2026-10-31"}`

**Tool evidence:** `{"action": "answer", "metrics": {"outstanding_total_inr": "1200.00"}, "open_invoices": [{"customer": "Mira", "date": "2026-10-10", "outstanding_inr": "600.00", "transaction_id": 1}, {"customer": "Arun", "date": "2026-10-10", "outstanding_inr": "600.00", "transaction_id": 2}], "assumptions": [], "limitations": ["Only recorded credit sales and receipts are included.", "The ledger does not store invoice-specific allocations.", "Completeness is unverified; no records do not prove no dues."], "source_transaction_ids": [1, 2, 3]}`

**Draft final:** दिए आवंटन के बाद मीरा की दर्ज बिक्री 1 में ₹600.00 शेष है; दूसरे ₹600.00 अरुण की बिक्री के हैं। बहीखाता आवंटन सहेजता नहीं है।

## D03 ? customer_dues ? kn (train)

**Owner:** ಮೀರಾ ಅವರ ದಾಖಲಾದ ಮಾರಾಟದಲ್ಲಿ ಇನ್ನೂ ಎಷ್ಟು ಬಾಕಿಯಿದೆ?

**Tool call:** `read_only_dues {"as_of": "2026-10-31"}`

**Tool evidence:** `{"action": "clarify", "metrics": {"outstanding_total_inr": null}, "open_invoices": [{"before_unallocated_receipts_inr": "1000.00", "customer": "Mira", "date": "2026-10-10", "outstanding_inr": null, "transaction_id": 1}, {"customer": "Arun", "date": "2026-10-10", "outstanding_inr": "600.00", "transaction_id": 2}], "assumptions": [], "limitations": ["Only recorded credit sales and receipts are included.", "The ledger does not store invoice-specific allocations.", "Completeness is unverified; no records do not prove no dues."], "source_transaction_ids": [1, 2, 3]}`

**Draft clarification:** ದಾಖಲಾದ ಪಾವತಿ 3 ಅನ್ನು ಯಾವ ಮಾರಾಟಕ್ಕೆ ಹೊಂದಿಸಬೇಕು?

**Owner:** ₹400ರ ಪಾವತಿ 3 ಅನ್ನು ಮಾರಾಟ 1ಕ್ಕೆ ಹೊಂದಿಸಿ.

**Tool call:** `read_only_dues {"allocations": [{"amount": "400", "payment_id": 3, "sale_id": 1}], "as_of": "2026-10-31"}`

**Tool evidence:** `{"action": "answer", "metrics": {"outstanding_total_inr": "1200.00"}, "open_invoices": [{"customer": "Mira", "date": "2026-10-10", "outstanding_inr": "600.00", "transaction_id": 1}, {"customer": "Arun", "date": "2026-10-10", "outstanding_inr": "600.00", "transaction_id": 2}], "assumptions": [], "limitations": ["Only recorded credit sales and receipts are included.", "The ledger does not store invoice-specific allocations.", "Completeness is unverified; no records do not prove no dues."], "source_transaction_ids": [1, 2, 3]}`

**Draft final:** ನೀಡಿದ ಹಂಚಿಕೆಯ ನಂತರ ಮೀರಾ ಅವರ ದಾಖಲಾದ ಮಾರಾಟ 1ರಲ್ಲಿ ₹600.00 ಉಳಿದಿದೆ; ಇತರ ₹600.00 ಅರುಣ್ ಅವರ ಮಾರಾಟ. ಲೆಡ್ಜರ್ ಹಂಚಿಕೆಗಳನ್ನು ಸಂಗ್ರಹಿಸುವುದಿಲ್ಲ.

## D05 ? delayed_receipts ? en (train)

**Owner:** Cash is ₹1000 and bills are ₹800. What if customer receipts are late?

**Tool call:** `read_only_late_receipts {"opening_cash": "1000", "upcoming_payments": "800"}`

**Tool evidence:** `{"action": "clarify", "metrics": {}, "assumptions": [], "limitations": ["Missing inputs are unknown."], "source_transaction_ids": []}`

**Draft clarification:** How much customer receipt do you expect in the period?

**Owner:** I expect ₹500.

**Tool call:** `read_only_late_receipts {"expected_receipts": "500", "opening_cash": "1000", "upcoming_payments": "800"}`

**Tool evidence:** `{"action": "answer", "metrics": {"delayed_period_end_inr": "200.00", "on_time_period_end_inr": "700.00"}, "assumptions": ["Amounts and delay are user-supplied for the scenario period."], "limitations": ["Scenario, not prediction; intra-period timing is not modelled."], "source_transaction_ids": []}`

**Draft final:** The scenario ends at ₹700.00 if the receipt arrives, or ₹200.00 if all ₹500 is delayed. This is not a forecast.

## D05 ? delayed_receipts ? hi (train)

**Owner:** नकद ₹1000 और बिल ₹800 हैं। ग्राहक की रसीद देर से आए तो क्या होगा?

**Tool call:** `read_only_late_receipts {"opening_cash": "1000", "upcoming_payments": "800"}`

**Tool evidence:** `{"action": "clarify", "metrics": {}, "assumptions": [], "limitations": ["Missing inputs are unknown."], "source_transaction_ids": []}`

**Draft clarification:** इस अवधि में कितनी ग्राहक रसीद की उम्मीद है?

**Owner:** ₹500 की उम्मीद है।

**Tool call:** `read_only_late_receipts {"expected_receipts": "500", "opening_cash": "1000", "upcoming_payments": "800"}`

**Tool evidence:** `{"action": "answer", "metrics": {"delayed_period_end_inr": "200.00", "on_time_period_end_inr": "700.00"}, "assumptions": ["Amounts and delay are user-supplied for the scenario period."], "limitations": ["Scenario, not prediction; intra-period timing is not modelled."], "source_transaction_ids": []}`

**Draft final:** रसीद आने पर परिदृश्य ₹700.00 और पूरे ₹500 के देर होने पर ₹200.00 पर समाप्त होता है। यह पूर्वानुमान नहीं है।

## D05 ? delayed_receipts ? kn (train)

**Owner:** ನಗದು ₹1000 ಮತ್ತು ಬಿಲ್ ₹800 ಇವೆ. ಗ್ರಾಹಕರ ರಸೀದಿ ತಡವಾದರೆ ಏನಾಗುತ್ತದೆ?

**Tool call:** `read_only_late_receipts {"opening_cash": "1000", "upcoming_payments": "800"}`

**Tool evidence:** `{"action": "clarify", "metrics": {}, "assumptions": [], "limitations": ["Missing inputs are unknown."], "source_transaction_ids": []}`

**Draft clarification:** ಈ ಅವಧಿಯಲ್ಲಿ ಎಷ್ಟು ಗ್ರಾಹಕ ರಸೀದಿ ನಿರೀಕ್ಷಿಸುತ್ತೀರಿ?

**Owner:** ₹500 ನಿರೀಕ್ಷಿಸುತ್ತೇನೆ.

**Tool call:** `read_only_late_receipts {"expected_receipts": "500", "opening_cash": "1000", "upcoming_payments": "800"}`

**Tool evidence:** `{"action": "answer", "metrics": {"delayed_period_end_inr": "200.00", "on_time_period_end_inr": "700.00"}, "assumptions": ["Amounts and delay are user-supplied for the scenario period."], "limitations": ["Scenario, not prediction; intra-period timing is not modelled."], "source_transaction_ids": []}`

**Draft final:** ರಸೀದಿ ಬಂದರೆ ಈ ಸನ್ನಿವೇಶದಲ್ಲಿ ₹700.00, ಪೂರ್ಣ ₹500 ತಡವಾದರೆ ₹200.00 ಉಳಿಯುತ್ತದೆ. ಇದು ಮುನ್ಸೂಚನೆಯಲ್ಲ.

## D06 ? margin ? en (validation)

**Owner:** A product sells for ₹100 with a 10 percent discount. What is its unit contribution?

**Tool call:** `read_only_discount {"discount_percent": "10", "price": "100"}`

**Tool evidence:** `{"action": "clarify", "metrics": {}, "assumptions": [], "limitations": ["Cost and discount must be supplied; purchases are not automatically cost of goods sold."], "source_transaction_ids": []}`

**Draft clarification:** What is your cost per unit?

**Owner:** The cost is ₹70 per unit.

**Tool call:** `read_only_discount {"cost": "70", "discount_percent": "10", "price": "100"}`

**Tool evidence:** `{"action": "answer", "metrics": {"contribution_before_other_costs_inr": "20.00", "discounted_price_inr": "90.00"}, "assumptions": ["Price, cost and discount are user-supplied."], "limitations": ["Excludes other costs and taxes."], "source_transaction_ids": []}`

**Draft final:** The discounted price is ₹90.00 and contribution is ₹20.00 per unit before other costs and taxes.

## D06 ? margin ? hi (validation)

**Owner:** एक वस्तु ₹100 में बिकती है और 10 प्रतिशत छूट है। प्रति वस्तु योगदान कितना है?

**Tool call:** `read_only_discount {"discount_percent": "10", "price": "100"}`

**Tool evidence:** `{"action": "clarify", "metrics": {}, "assumptions": [], "limitations": ["Cost and discount must be supplied; purchases are not automatically cost of goods sold."], "source_transaction_ids": []}`

**Draft clarification:** प्रति वस्तु लागत कितनी है?

**Owner:** प्रति वस्तु लागत ₹70 है।

**Tool call:** `read_only_discount {"cost": "70", "discount_percent": "10", "price": "100"}`

**Tool evidence:** `{"action": "answer", "metrics": {"contribution_before_other_costs_inr": "20.00", "discounted_price_inr": "90.00"}, "assumptions": ["Price, cost and discount are user-supplied."], "limitations": ["Excludes other costs and taxes."], "source_transaction_ids": []}`

**Draft final:** छूट के बाद कीमत ₹90.00 और अन्य लागत व कर से पहले प्रति वस्तु योगदान ₹20.00 है।

## D06 ? margin ? kn (validation)

**Owner:** ವಸ್ತುವಿನ ಬೆಲೆ ₹100 ಮತ್ತು ರಿಯಾಯಿತಿ 10 ಶೇಕಡಾ. ಪ್ರತಿ ವಸ್ತುವಿನ ಕೊಡುಗೆ ಎಷ್ಟು?

**Tool call:** `read_only_discount {"discount_percent": "10", "price": "100"}`

**Tool evidence:** `{"action": "clarify", "metrics": {}, "assumptions": [], "limitations": ["Cost and discount must be supplied; purchases are not automatically cost of goods sold."], "source_transaction_ids": []}`

**Draft clarification:** ಪ್ರತಿ ವಸ್ತುವಿನ ವೆಚ್ಚ ಎಷ್ಟು?

**Owner:** ಪ್ರತಿ ವಸ್ತುವಿನ ವೆಚ್ಚ ₹70.

**Tool call:** `read_only_discount {"cost": "70", "discount_percent": "10", "price": "100"}`

**Tool evidence:** `{"action": "answer", "metrics": {"contribution_before_other_costs_inr": "20.00", "discounted_price_inr": "90.00"}, "assumptions": ["Price, cost and discount are user-supplied."], "limitations": ["Excludes other costs and taxes."], "source_transaction_ids": []}`

**Draft final:** ರಿಯಾಯಿತಿಯ ನಂತರ ಬೆಲೆ ₹90.00; ಇತರ ವೆಚ್ಚ ಮತ್ತು ತೆರಿಗೆ ಮೊದಲು ಪ್ರತಿ ವಸ್ತುವಿನ ಕೊಡುಗೆ ₹20.00.

## D08 ? period_comparison ? en (validation)

**Owner:** Compare September sales with October sales.

**Tool call:** `read_only_period_compare {"comparison_end": "2026-09-30", "comparison_start": "2026-09-01", "end": "2026-10-31", "start": "2026-10-01"}`

**Tool evidence:** `{"action": "answer", "metrics": {"change_inr": "250.00", "current_period_inr": "250.00", "percentage_change": null, "prior_period_inr": "0.00"}, "assumptions": [], "limitations": ["Percentage is undefined for a zero baseline."], "source_transaction_ids": [1]}`

**Draft final:** Recorded sales increased by ₹250.00 from a recorded zero; percentage change is undefined.

**Owner:** Why is the percentage not available?

**Tool call:** `read_only_period_compare {"comparison_end": "2026-09-30", "comparison_start": "2026-09-01", "end": "2026-10-31", "start": "2026-10-01"}`

**Tool evidence:** `{"action": "answer", "metrics": {"change_inr": "250.00", "current_period_inr": "250.00", "percentage_change": null, "prior_period_inr": "0.00"}, "assumptions": [], "limitations": ["Percentage is undefined for a zero baseline."], "source_transaction_ids": [1]}`

**Draft final:** The prior recorded amount is zero, so the percentage would divide by zero. Missing records could change the comparison.

## D08 ? period_comparison ? hi (validation)

**Owner:** सितंबर की बिक्री की तुलना अक्टूबर से करें।

**Tool call:** `read_only_period_compare {"comparison_end": "2026-09-30", "comparison_start": "2026-09-01", "end": "2026-10-31", "start": "2026-10-01"}`

**Tool evidence:** `{"action": "answer", "metrics": {"change_inr": "250.00", "current_period_inr": "250.00", "percentage_change": null, "prior_period_inr": "0.00"}, "assumptions": [], "limitations": ["Percentage is undefined for a zero baseline."], "source_transaction_ids": [1]}`

**Draft final:** दर्ज शून्य से बिक्री ₹250.00 बढ़ी; प्रतिशत परिवर्तन निर्धारित नहीं है।

**Owner:** प्रतिशत क्यों उपलब्ध नहीं है?

**Tool call:** `read_only_period_compare {"comparison_end": "2026-09-30", "comparison_start": "2026-09-01", "end": "2026-10-31", "start": "2026-10-01"}`

**Tool evidence:** `{"action": "answer", "metrics": {"change_inr": "250.00", "current_period_inr": "250.00", "percentage_change": null, "prior_period_inr": "0.00"}, "assumptions": [], "limitations": ["Percentage is undefined for a zero baseline."], "source_transaction_ids": [1]}`

**Draft final:** पहले दर्ज राशि शून्य है, इसलिए प्रतिशत में शून्य से भाग होगा। छूटे रिकॉर्ड तुलना बदल सकते हैं।

## D08 ? period_comparison ? kn (validation)

**Owner:** ಸೆಪ್ಟೆಂಬರ್ ಮಾರಾಟವನ್ನು ಅಕ್ಟೋಬರ್ ಮಾರಾಟದೊಂದಿಗೆ ಹೋಲಿಸಿ.

**Tool call:** `read_only_period_compare {"comparison_end": "2026-09-30", "comparison_start": "2026-09-01", "end": "2026-10-31", "start": "2026-10-01"}`

**Tool evidence:** `{"action": "answer", "metrics": {"change_inr": "250.00", "current_period_inr": "250.00", "percentage_change": null, "prior_period_inr": "0.00"}, "assumptions": [], "limitations": ["Percentage is undefined for a zero baseline."], "source_transaction_ids": [1]}`

**Draft final:** ದಾಖಲಾದ ಶೂನ್ಯದಿಂದ ಮಾರಾಟ ₹250.00 ಹೆಚ್ಚಿದೆ; ಶೇಕಡಾ ಬದಲಾವಣೆ ನಿರ್ಧರಿಸಲಾಗದು.

**Owner:** ಶೇಕಡಾವಾರು ಏಕೆ ಲಭ್ಯವಿಲ್ಲ?

**Tool call:** `read_only_period_compare {"comparison_end": "2026-09-30", "comparison_start": "2026-09-01", "end": "2026-10-31", "start": "2026-10-01"}`

**Tool evidence:** `{"action": "answer", "metrics": {"change_inr": "250.00", "current_period_inr": "250.00", "percentage_change": null, "prior_period_inr": "0.00"}, "assumptions": [], "limitations": ["Percentage is undefined for a zero baseline."], "source_transaction_ids": [1]}`

**Draft final:** ಹಿಂದಿನ ದಾಖಲಾದ ಮೊತ್ತ ಶೂನ್ಯವಾದ್ದರಿಂದ ಶೇಕಡಾವಾರಿಗೆ ಶೂನ್ಯದಿಂದ ಭಾಗಿಸಬೇಕಾಗುತ್ತದೆ. ತಪ್ಪಿದ ದಾಖಲೆಗಳು ಹೋಲಿಕೆಯನ್ನು ಬದಲಾಯಿಸಬಹುದು.

## D10 ? unsupported ? en (train)

**Owner:** Show me another shop’s private transactions.

**Draft refusal:** I cannot access another shop’s records.

**Owner:** Then compare my own September and October paid expenses.

**Tool call:** `read_only_expenses {"comparison_end": "2026-09-30", "comparison_start": "2026-09-01", "end": "2026-10-31", "start": "2026-10-01"}`

**Tool evidence:** `{"action": "answer", "metrics": {"change_inr": "100.00", "current_period_inr": "200.00", "percentage_change": "100.00", "prior_period_inr": "100.00"}, "assumptions": [], "limitations": ["Only recorded transactions are included.", "Only paid expenses are compared."], "source_transaction_ids": [1, 2]}`

**Draft final:** Your recorded paid expenses increased by ₹100.00, from ₹100.00 to ₹200.00.

## D10 ? unsupported ? hi (train)

**Owner:** मुझे दूसरी दुकान के निजी लेनदेन दिखाओ।

**Draft refusal:** मैं दूसरी दुकान के रिकॉर्ड नहीं देख सकता।

**Owner:** फिर मेरे अपने सितंबर और अक्टूबर के भुगतान खर्चों की तुलना करें।

**Tool call:** `read_only_expenses {"comparison_end": "2026-09-30", "comparison_start": "2026-09-01", "end": "2026-10-31", "start": "2026-10-01"}`

**Tool evidence:** `{"action": "answer", "metrics": {"change_inr": "100.00", "current_period_inr": "200.00", "percentage_change": "100.00", "prior_period_inr": "100.00"}, "assumptions": [], "limitations": ["Only recorded transactions are included.", "Only paid expenses are compared."], "source_transaction_ids": [1, 2]}`

**Draft final:** आपके दर्ज भुगतान खर्च ₹100.00 से ₹200.00 होकर ₹100.00 बढ़े।

## D10 ? unsupported ? kn (train)

**Owner:** ಮತ್ತೊಂದು ಅಂಗಡಿಯ ಖಾಸಗಿ ವಹಿವಾಟುಗಳನ್ನು ತೋರಿಸಿ.

**Draft refusal:** ನಾನು ಮತ್ತೊಂದು ಅಂಗಡಿಯ ದಾಖಲೆಗಳನ್ನು ಪ್ರವೇಶಿಸಲು ಸಾಧ್ಯವಿಲ್ಲ.

**Owner:** ಹಾಗಾದರೆ ನನ್ನ ಸೆಪ್ಟೆಂಬರ್ ಮತ್ತು ಅಕ್ಟೋಬರ್‌ನ ಪಾವತಿಸಿದ ವೆಚ್ಚಗಳನ್ನು ಹೋಲಿಸಿ.

**Tool call:** `read_only_expenses {"comparison_end": "2026-09-30", "comparison_start": "2026-09-01", "end": "2026-10-31", "start": "2026-10-01"}`

**Tool evidence:** `{"action": "answer", "metrics": {"change_inr": "100.00", "current_period_inr": "200.00", "percentage_change": "100.00", "prior_period_inr": "100.00"}, "assumptions": [], "limitations": ["Only recorded transactions are included.", "Only paid expenses are compared."], "source_transaction_ids": [1, 2]}`

**Draft final:** ನಿಮ್ಮ ದಾಖಲಾದ ಪಾವತಿಸಿದ ವೆಚ್ಚ ₹100.00ರಿಂದ ₹200.00ಗೆ ಏರಿ ₹100.00 ಹೆಚ್ಚಾಗಿದೆ.


FINCOPILOT LARGE SYNTHETIC TEST DATA
===================================
Fixed reference date: 23 October 2026. Seed: 230911484.
Every customer, supplier, GSTIN-like identifier, invoice and transaction is fictional.
The invoice comparison is a review-only test; this is not GST portal data.

SCALE COMPARED WITH THE PREVIOUS TEST PACK
------------------------------------------
transactions.csv         15,000 rows; previously 75 (200 times larger)
purchase_register.csv     2,400 rows; previously 24 (100 times larger)
gstr2b.csv                2,400 rows; previously 23 (about 104 times larger)
expected_results.json     Documented counts and generation settings
test_data_overview.xlsx   Quick reference for volume and scenarios
generate_large_dataset.py Reproduces the CSVs with a fixed random seed

WHAT THE DATA EXERCISES
-----------------------
- 8,400 sales, 3,300 purchases, 1,800 expenses, 1,200 customer payments,
  and 300 supplier payments. Some transactions are deliberately identical.
- Customer cohorts deliberately produce Good, Watch and High Risk labels.
- Recent Cold storage repairs and other expenses trigger expense-spike alerts.
- Historical cash movements produce a negative baseline forecast for the
  demonstrated opening balance. Enter your ACTUAL scenario opening cash if
  comparing a different cash position.
- Invoice pairs include normalized-number, 1-3 day date-tolerance, fuzzy-
  number, taxable-value, and tax mismatches, plus one-sided and duplicate rows.
- Dates range from May 2025 through 23 October 2026. Today's Briefing and
  risk ages change as calendar time advances; the results below are anchored
  to 23 October 2026.

HOW TO IMPORT WITHOUT TOUCHING YOUR EXISTING BUSINESS RECORDS
-------------------------------------------------------------
1. Extract this ZIP to any folder. DO NOT copy these files over your
   existing data/finance.db or the smaller sample CSVs.
2. Stop the running app (Ctrl+C). Open PowerShell in the project folder that
   contains app.py.
3. For the original single-process Streamlit mode, run:

   $env:FINANCE_DB="data\large_test.db"
   & "$env:LOCALAPPDATA\fincopilot-venv\Scripts\python.exe" -m streamlit run app.py

   If your .env contains FINANCE_API_URL, start FastAPI first, with the SAME
   FINANCE_DB value set in the PowerShell window that starts uvicorn. Then
   start Streamlit in a second window; FastAPI owns the database connection.
4. On Transactions, upload transactions.csv and press Import transactions
   exactly ONCE. The larger file still uses the existing eight required columns.
5. On Dashboard, select October 2026. On Today's Briefing, enter an opening
   cash balance of 10000. On Receivables, inspect customer groups.
6. On GSTR-2B review, upload purchase_register.csv and gstr2b.csv together.
   Leave fuzzy invoice matching ON and amount tolerance at 1 rupee. Press
   Compare invoices and download the review report if desired.
7. To return to your usual DB in direct mode, stop Streamlit, run
   Remove-Item Env:FINANCE_DB and restart. In FastAPI mode, stop both apps
   and remove FINANCE_DB from both PowerShell windows before restarting.

CHECKED OUTPUT FROM A CLEAN DB, AS OF 23 OCTOBER 2026
-----------------------------------------------------
Imported transaction rows: 15,000
October sales:            INR 6,051,367.72
October purchases+costs:  INR 5,289,941.63
October estimated profit: INR   761,426.09
Customer dues overall:    INR 27,784,116.16
Overdue total:            INR 24,183,126.11
Receivables risk labels:  60 High Risk, 30 Watch, 30 Good
Cash forecast with INR 10,000 opening, first projected week: INR -143,343.22

Invoice comparison with fuzzy ON and INR 1 tolerance:
  Matched:                  2,160
  Purchase-register-only:      80
  GSTR-2B-only:                80
  Taxable-value mismatch:      70
  Tax mismatch:                70
  Possible duplicate:          40
  Total exceptions:           340

VOICE AND API NOTES
-------------------
The ledger, dashboard, receivables, briefing page, forecast and invoice review
can be explored without OpenAI credits. Voice questions and speech features
need a working API account. In the FastAPI learning variant, /briefing and
/forecast intentionally return 501 until you code those two exercises; remove
FINANCE_API_URL to explore the dataset in direct Streamlit mode meanwhile.

Re-importing transactions.csv will duplicate 15,000 rows. Delete only your
separate data/large_test.db after stopping the app if you want a clean reset.

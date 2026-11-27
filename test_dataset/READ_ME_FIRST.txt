FINCOPILOT TEST DATA — 22 OCTOBER 2026
====================================
All names, GSTINs and transactions in this pack are fictional.

FILES
transactions.csv         Upload on Transactions > Import transactions.
purchase_register.csv    Upload on GSTR-2B review > Purchase register.
gstr2b.csv               Upload on GSTR-2B review > GSTR-2B.
test_data_overview.xlsx  Optional workbook to inspect all three datasets.

START A CLEAN TEST SESSION (WINDOWS POWERSHELL)
1. Stop the running Streamlit app with Ctrl+C.
2. Open PowerShell in the project folder that contains app.py.
3. Run these two commands:

   $env:FINANCE_DB="data\test_demo.db"
   & "$env:LOCALAPPDATA\fincopilot-venv\Scripts\python.exe" -m streamlit run app.py

This creates a separate local test database. It does not change your usual
finance.db. Upload transactions.csv once. Do not import it twice.
When you finish, stop Streamlit, run Remove-Item Env:FINANCE_DB, and start
the app normally to use your usual database again.

TEST THE PAGES
1. Transactions: upload transactions.csv; expect 75 rows imported.
2. Dashboard: select October 2026. In a clean test database, sales show
   ₹127,550.00; purchases plus expenses ₹93,700.00; estimated profit
   ₹33,850.00; customer dues ₹208,400.00.
3. Today's Briefing: enter ₹10,000 as current cash balance. On 22 Oct 2026,
   alerts include overdue receivables, cash shortfall, largest customers,
   nine GSTR-2B exceptions (after step 5), transport expense spike, and the
   two identical Gupta General sales on 12 Oct.
4. Receivables: Patel Mart is High Risk, with ₹56,800 outstanding, including
   ₹43,000 overdue as of 22 Oct. Select Patel Mart and generate a reminder.
   The draft is only copied to the clipboard; it is never sent.
5. GSTR-2B review: upload the purchase register and GSTR-2B files. Keep fuzzy
   matching on and set allowed amount difference to ₹1. Expect 18 matches,
   three purchase-register-only, two GSTR-2B-only, one taxable-value mismatch,
   one tax mismatch and two possible duplicates. Download the exception CSV.
   Source rows and explanations appear in the report.
6. Cash-flow forecast: enter opening cash ₹10,000. The four-week projected
   closing cash is negative with this dataset. The exact weekly values depend
   on the day you run the app because it uses the last eight complete weeks.

The datasets contain date-tolerant invoice INV-017 and fuzzy number INV-018A.
Missing and mismatch examples are deliberate. The test pack does not determine
ITC eligibility or file GST returns.

The voice question and spoken-answer features need API credits. The ledger,
dashboard, briefing page, receivables page, forecast and CSV reconciliation
can be tested without API credits. A reminder uses a local template if the
LLM service is unavailable.

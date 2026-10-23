# Voice-Enabled Multi-Agent Finance Co-pilot for Indian Small Traders

This extends the working Streamlit prototype with a daily briefing, customer receivables follow-up, and more detailed offline GSTR-2B comparison. The original ledger, dashboard, voice transaction flow, and moving-average forecast remain in place. It is a single-user classroom demo, not accounting or tax filing software.

## Windows setup and run in Chrome

1. Install Python 3.10 or newer from python.org. During setup, select **Add Python to PATH**.
2. Extract the ZIP. Open PowerShell inside the `finance_copilot` folder (the one with `app.py`).
3. Run (this keeps the Python environment outside OneDrive, which can block creation of `.venv` on some Windows setups):

```powershell
py -m venv "$env:LOCALAPPDATA\fincopilot-venv"
& "$env:LOCALAPPDATA\fincopilot-venv\Scripts\python.exe" -m pip install -r requirements.txt
Copy-Item .env.example .env
notepad .env
& "$env:LOCALAPPDATA\fincopilot-venv\Scripts\python.exe" -m streamlit run app.py
```

Put a real OpenAI API key in `.env` before starting the voice or text-question features. Keep `.env` private. The browser usually opens automatically; otherwise go to `http://localhost:8501` in Chrome. To stop, press Ctrl+C in PowerShell. An iPhone is not needed.

If upgrading an earlier copy, keep your existing `.env` and `data/finance.db` files. The extension adds pages and agent logic while migrating the reconciliation table on startup. Do not overwrite your existing `.env` or `data/finance.db`.

## Sample data and workflow

Upload `data/sample_sales.csv` on **Transactions** and press **Import transactions** once; importing twice duplicates rows. Change the dashboard month to the dates in the sample file (the sample dates are generated around October 2026). For GST review, upload `data/sample_purchase_register.csv` and `data/sample_gstr2b.csv` together. The data contains exact matches, formatting differences, mismatches, duplicates, and one-sided records. A local SQLite database is created automatically at `data/finance.db`. To reset a demo, stop the app and delete that database file.

The CSV columns for the ledger are `date,type,party,item,quantity,amount,payment_mode,status`. Dates are `YYYY-MM-DD`; amounts and quantities are positive; type is `sale`, `purchase`, `expense`, `customer_payment`, or `supplier_payment`; mode is `cash`, `upi`, `bank`, or `credit`. Credit rows are `unpaid`, while other rows are `paid`. Customer payments reduce outstanding credit sales for the same party. Only CSVs you choose are read; no bank or portal connection exists.

The invoice files need `supplier_gstin,invoice_no,invoice_date,taxable_value,tax_amount`. The GSTR-2B page offers a configurable rupee amount tolerance, one-to-one fuzzy invoice matching, supplier-level exception counts, and a plain-language explanation and next action for every exception. Invoice numbers are normalized to uppercase alphanumerics. Matching is one-to-one by GSTIN, number, and date, then allows up to three days' date difference and optionally close number spellings with small value differences. Differences above ₹1 are flagged. Duplicate source keys are reported. Taxable and tax differences are absolute sums across paired records only, not one-sided totals.

## Voice and environment

The one selected provider is OpenAI for English transcription (`OPENAI_STT_MODEL`), wording/intent extraction (`OPENAI_LLM_MODEL`), and spoken MP3 (`OPENAI_TTS_MODEL`). These are configurable in `.env`. Voice recording uses the browser microphone and the `st.audio_input()` widget; permit microphone access in Chrome. Text entry is available on both voice screens, but interpretation and speech generation still need the API key. Internet access and available API credits are required. Without a key, CSV, ledger, dashboard, forecast, and reconciliation still work locally.

The model never receives database access or SQL execution. Fixed SQL/pandas code computes every amount. A proposed voice transaction is kept in a proposal table. It is written to the ledger only after you correct fields, review the read-back, and press **Confirm and save transaction**. The audit log shows proposals and confirmations. The simple forecast uses average cash movement from eight complete weeks, excludes unpaid credit entries, and shifts customer-payment receipts one week in the late scenario. It is an estimate. The review-only invoice report does not determine tax credit eligibility.

## Five-minute Saturday demo

- **0:00–0:40:** Open Transactions, import `sample_sales.csv`, show the editable ledger and manual form.
- **0:40–1:25:** Open Dashboard, select October 2026, explain sales, costs, estimated profit, dues and charts.
- **1:25–2:25:** Ask three finance questions using the microphone or typed backup: sales, customer dues, and cash flow. Show intent, database result, and spoken response.
- **2:25–3:15:** Say or type “Add sale to Sharma Stores, 12000 rupees, cash, today.” Correct the proposal if needed, review its audio read-back, then confirm. Show the ledger row and audit record.
- **3:15–4:00:** Enter an opening balance on Cash-flow forecast; compare baseline with late customer payments.
- **4:00–5:00:** Upload both sample invoice CSVs, run reconciliation, inspect exceptions, download the CSV, and read the review-only disclaimer.

## Known limitations and later roadmap

This prototype has one local demo business, no authentication, a fixed 30-day credit term, FIFO allocation of recorded customer payments, and no inventory-aware profit calculation. Voice quality depends on microphone and API access. Forecasts assume past average weekly cash movement repeats; the late scenario is deliberately simple. Invoice matching is a review aid and requires human validation, especially for fuzzy or duplicate cases. In the remaining project work, evaluate multilingual speech, richer payment allocation and forecasting, and separately designed integrations only after reviewing permissions, reliability, privacy, and applicable tax requirements. No integration or filing code is included here.

## Three added features

**Today's Briefing** prioritizes alerts for overdue customer balances, the largest overdue customers, potential cash shortfall, invoice exceptions from the latest uploaded reconciliation, expense spikes, and possible duplicate ledger entries. Enter a current cash balance to supply the forecast starting point (the default is ₹0). Each alert includes its reason, next action, and transaction IDs, invoice rows, or calculation inputs. Recent expense spikes mean a category's last seven days of spending is at least ₹1,000 and more than twice the greater of ₹250 or its average weekly spend over the preceding four weeks. Duplicate warnings compare date, type, party, item and amount. The voice question “What should I focus on today?” speaks at most five highest-priority alerts.

**Receivables** lists customer outstanding and overdue balances, oldest unpaid sale date, days overdue, open invoice count and risk label. This prototype assumes each credit sale is due **30 days after its sale date** and applies recorded customer payments to that customer's oldest open credit sale first. Good means no overdue amount; Watch means 1–30 days overdue; High Risk means over 30 days. Select a customer, generate a draft and use **Copy message** to place it on the clipboard. The app never sends the message. Voice/text questions also support “Which customers owe me the most?” and “Draft a reminder for Sharma Stores.” Use an exact customer name as shown on the page.

**Smarter GSTR-2B review** matches normalized invoice numbers with dates up to three days apart, optionally matches close invoice-number spellings when taxable values are within ₹100 or the selected tolerance, flags duplicate invoice numbers per supplier, and groups exception counts by supplier. The chosen tolerance determines whether a paired value or tax amount becomes a mismatch. The exception CSV includes source row numbers, an explanation, and a suggested manual check. All output is review-only; it does not determine ITC eligibility or file GST returns.

The database adds a nullable `details_json` column to `reconciliation_runs` automatically at startup. Existing rows and transaction records remain in place. Historical reconciliation runs have summary counts only; run a new comparison to make source-row details available to the briefing.

### Short extension demo (about three minutes)

1. **Briefing (0:00–1:00):** Import the sample sales CSV once if the ledger is empty. Open Today's Briefing and enter an opening cash balance. Show the prioritized alerts and expand one source-record panel. Ask “What should I focus on today?” on Finance questions to hear a short summary.
2. **Receivables (1:00–2:00):** Open Receivables. Explain the 30-day term and risk labels, select a customer, generate a reminder, then copy the draft. Ask “Which customers owe me the most?”
3. **GSTR-2B (2:00–3:00):** Upload both sample invoice CSVs, choose ₹1 tolerance and compare. Show the supplier summary, one mismatch explanation, a duplicate, and the downloadable exception CSV. Read the review-only disclaimer.

Run the focused checks with `python evaluation.py` from the project folder. They cover fuzzy matching, duplicate detection, overdue payment allocation, and alert source references.

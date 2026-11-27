"""Local finance workspace."""
from services.locale_runtime import translated_alert, reminder_text
from services.locale_runtime import T, language, display_frame, column_config, error_text
from datetime import date
import sqlite3

import pandas as pd
import streamlit as st
from dotenv import load_dotenv

load_dotenv()
from database import audit, audits, dashboard, delete_transaction, init_db, ledger, update_transaction
from ingestion import import_csv
from agents import bookkeeping_agent, briefing_agent, cashflow_agent, gst_agent, orchestrator, receivables_agent, voice_agent
from utils.validation import TYPES, MODES, validate_transaction
from ui import setup_theme, brand, page_header, section, metric, callout, answer_box, copy_message
from branding import favicon
from landing import render_home
from agents.sales_advisor import money as indian_money
from utils.upload_safety import safe_csv_bytes

st.set_page_config(page_title="fincopilot · Trader workspace", page_icon=favicon(), layout="wide", initial_sidebar_state="expanded")
from services import auth, auth_ui, tour_store, tour_ui, localization, localized_answers
import services as _services
# Streamlit may retain imported modules across reruns after an in-place update.
if getattr(_services, '_auth_revision', None) != '20261127-session-v1':
    import importlib
    from services import business_context as _business_context
    importlib.reload(_business_context)
    importlib.reload(auth)
    importlib.reload(auth_ui)
    _services._auth_revision = '20261127-session-v1'
from services.business_context import set_business, bind_session
# Load the speech and intent update into an already-running Streamlit process
# without clearing the user's session or an in-progress transaction proposal.
if not getattr(_services, '_speech_intent_update_loaded', False):
    import importlib
    from services import llm as _llm, text_to_speech as _tts, audio_player as _player
    for _module in (_llm, _tts, _player, localized_answers, orchestrator):
        importlib.reload(_module)
    _services._speech_intent_update_loaded = True
if getattr(_services, '_reporting_revision', None) != '20261127-deterministic':
    import importlib
    from agents import reporting_agent as _reporting_agent
    importlib.reload(_reporting_agent)
    importlib.reload(orchestrator)
    _services._reporting_revision = '20261127-deterministic'
if getattr(_services, '_advisor_build_revision', None) != '20261127-retail-v8':
    import importlib
    from services import advisor_tools as _advisor_tools, advisor_retail_tools as _retail_tools, advisor_retail_conversation as _retail_conversation, advisor_store as _advisor_store, advisor_references as _advisor_references, advisor as _advisor, advisor_ui as _advisor_ui
    for _module in (_advisor_tools, _retail_tools, _retail_conversation, _advisor_store, _advisor_references, _advisor, _advisor_ui):
        importlib.reload(_module)
    _services._advisor_build_revision = '20261127-retail-v8'
set_business(None)
init_db()
auth.migrate()
tour_store.migrate()
localization.migrate()
account = auth_ui.gate()
setup_theme()
bind_session(st.session_state['_session_token'], account['id'], auth_ui.session_owner())
brand()
tour_ui.render(account['language'])
PAGES = ["Home", "Dashboard", "Today's Briefing", "Receivables", "Transactions", "Finance questions", "Voice transaction", "Cash-flow forecast", "GSTR-2B review", "GST invoices", "Audit log"]
page = st.sidebar.radio("Workspace", PAGES, key="workspace_page", label_visibility="collapsed", format_func=lambda value: localization.tr(value, account.get("language_code", "en")) )
st.sidebar.caption(T('Your preference controls interface text and spoken responses.'))




from services.audio_player import speech_player


def money(value):
    return indian_money(f'{value:.2f}')


def month_control(key):
    picked = st.date_input(T("Select month"), value=date.today().replace(day=1), key=key)
    return picked.strftime("%Y-%m")


def show_error(exc):
    st.error(error_text(exc))


def chart_or_empty(frame, kind, x, y):
    if frame.empty:
        st.info(localization.tr("No transactions for this month yet.", account.get("language_code", "en")))
    elif kind == "line":
        st.line_chart(display_frame(frame).set_index(T(x))[T(y)], color="#596F9D", height=255)
    else:
        st.bar_chart(display_frame(frame).set_index(T(x))[T(y)], color="#806D9E", height=255, horizontal=True)


if page == "Home":
    render_home()

elif page == "Dashboard":
    top, picker = st.columns([3.2, 1], vertical_alignment="bottom")
    with top:
        page_header("Overview", localization.tr("Your business at a glance", account.get("language_code", "en")), "Understand sales, spending and money still owed to you.")
    with picker:
        month = month_control("dash_month")
    try:
        data = dashboard(month)
        if data['recent'].empty:
            st.info(T('Your shop has no transactions yet. Open Transactions to add records or import a CSV.'))
        a, b, c, d = st.columns(4)
        with a: metric(localization.tr("Total sales", account.get("language_code", "en")), money(data["sales"]), localization.tr("Selected month", account.get("language_code", "en")), "↗")
        with b: metric(localization.tr("Purchases + expenses", account.get("language_code", "en")), money(data["costs"]), localization.tr("Selected month", account.get("language_code", "en")), "↘")
        with c: metric(localization.tr("Estimated profit", account.get("language_code", "en")), money(data["profit"]), "Sales less costs", "₹")
        with d: metric(localization.tr("Customer dues", account.get("language_code", "en")), money(data["dues"]), "Outstanding overall", "◷")
        section("Performance", "A closer look at the selected month")
        left, right = st.columns([1.25, 1], gap="medium")
        with left:
            with st.container(border=True):
                st.subheader(T("Daily sales"), divider=False)
                chart_or_empty(data["daily"], "line", "date", "sales")
        with right:
            with st.container(border=True):
                st.subheader(T("Top customers"), divider=False)
                chart_or_empty(data["customers"], "bar", "party", "sales")
        left, right = st.columns([1, 1.25], gap="medium")
        with left:
            with st.container(border=True):
                st.subheader(T("Expense categories"), divider=False)
                chart_or_empty(data["expenses"], "bar", "item", "amount")
        with right:
            with st.container(border=True):
                st.subheader(T("Recent activity"), divider=False)
                st.dataframe(display_frame(data["recent"]), width="stretch", hide_index=True, height=255)
        st.caption(T("Estimated profit = sales minus purchases and expenses, without inventory or tax adjustments. Customer dues = unpaid credit sales less recorded customer payments by party."))
    except (ValueError, sqlite3.Error) as exc:
        show_error(exc)

elif page == "Today's Briefing":
    page_header("Daily priorities", "Today's Briefing", "Actionable alerts from your ledger, cash estimate and latest offline invoice review.")
    opening_cash = st.number_input(T("Current cash balance for the estimate (₹)"), value=0.0,
                                   step=1000.0, key="briefing_opening_cash")
    st.caption(T("Overdue means more than 30 days after a credit sale. Cash projections use the balance entered above."))
    try:
        alerts = briefing_agent.generate(opening_cash)
        if not alerts:
            callout("No priority alerts were found in the current records. Import transactions or run a GSTR-2B comparison to review more signals.")
        for index, source_alert in enumerate(alerts, start=1):
            alert = translated_alert(source_alert)
            with st.container(border=True):
                st.caption(T('{v0} · {v1} · PRIORITY {v2}', v0=format(index, '02d'), v1=alert['category'].upper(), v2=alert['priority']))
                st.subheader(alert["what"])
                st.write(T("**Why it matters:**"), alert["why"])
                st.write(T("**Next action:**"), alert["next_action"])
                with st.expander(T("View source records / calculation")):
                    st.json(alert["sources"])
    except (ValueError, sqlite3.Error) as exc:
        show_error(exc)

elif page == "Receivables":
    page_header("Customer follow-up", "Receivables", "See unpaid balances and prepare a polite reminder for your review.")
    st.caption(T("A credit sale is due 30 days after its sale date. Customer payments are applied to oldest credit sales first. Risk: Good = no overdue amount; Watch = 1–30 days; High Risk = over 30 days."))
    try:
        balances = receivables_agent.customer_balances()
        if balances.empty:
            callout("There are no open customer credit sales in the ledger.")
        else:
            a, b, c = st.columns(3)
            with a: metric("Outstanding", money(balances.outstanding_balance.sum()), "All customers", "₹")
            with b: metric("Overdue", money(balances.overdue_amount.sum()), "Past 30-day terms", "◷")
            with c: metric("High risk", int((balances.risk_label == "High Risk").sum()), "Customers", "!")
            section("Customer balances", "Open credit sales after recorded receipts")
            st.dataframe(display_frame(balances.drop(columns=["transaction_ids"])), width="stretch", hide_index=True)
            section("Prepare a reminder")
            selected = st.selectbox(T("Customer"), balances.customer.tolist(), key="reminder_customer")
            if st.button(T("Generate reminder draft"), type="primary"):
                customer = receivables_agent.resolve_customer(selected, balances)
                st.session_state["reminder_facts"] = dict(customer)
                st.session_state["reminder_draft"] = reminder_text(customer)
                st.session_state["reminder_draft_customer"] = selected
                st.session_state[f"draft_edit_{selected}_{language()}"] = st.session_state["reminder_draft"]
            if st.session_state.get("reminder_draft") and st.session_state.get("reminder_draft_customer") == selected:
                st.text_area(T("Review and edit before copying"), value=reminder_text(st.session_state["reminder_facts"]),
                             height=165, key=f"draft_edit_{selected}_{language()}")
                copy_message(st.session_state.get(f"draft_edit_{selected}_{language()}", st.session_state["reminder_draft"]))
                st.caption(T("Draft only. The app does not send messages."))
    except (ValueError, sqlite3.Error) as exc:
        show_error(exc)

elif page == "Transactions":
    page_header("Bookkeeping", "Transactions", "Import a ledger, add entries and review everything in one place.")
    left, right = st.columns([.85, 1.15], gap="medium")
    with left:
        with st.container(border=True):
            st.subheader(localization.tr("Import CSV", account.get("language_code", "en")))
            st.caption(T("Upload your transaction ledger or use data/sample_sales.csv to explore."))
            uploaded = st.file_uploader(T("Transaction CSV"), type="csv", key="ledger_file", label_visibility="collapsed")
            st.caption(T('CSV limit: 2 MiB, 1,000 rows and 256 characters per field.'))
            st.caption(T("Required: date, type, party, item, quantity, amount, payment_mode, status"))
            if st.button(localization.tr("Import transactions", account.get("language_code", "en")), disabled=uploaded is None, type="primary", key="import_transactions_button"):
                try:
                    count = import_csv(uploaded)
                    st.success(T('Imported {v0} transactions', v0=count))
                except (ValueError, sqlite3.Error, pd.errors.ParserError, UnicodeError) as exc:
                    show_error(exc)
    with right:
        with st.container(border=True):
            st.subheader(T("Add a transaction"))
            with st.container(key="manual_create", border=False):
                col1, col2 = st.columns(2)
                with col1:
                    date_value = st.date_input(localization.tr("Date", account.get("language_code", "en")), value=date.today(), key="manual_date")
                    kind = st.selectbox(localization.tr("Type", account.get("language_code", "en")), sorted(TYPES), format_func=lambda v: localization.tr(v, account.get("language_code", "en")), key="manual_type")
                    party = st.text_input(localization.tr("Party", account.get("language_code", "en")), key="manual_party")
                    item = st.text_input(localization.tr("Item / expense category", account.get("language_code", "en")), key="manual_item")
                with col2:
                    quantity = st.number_input(localization.tr("Quantity", account.get("language_code", "en")), min_value=0.01, value=1.0, key="manual_quantity")
                    amount = st.number_input(localization.tr("Amount (₹)", account.get("language_code", "en")), min_value=0.01, value=100.0, key="manual_amount")
                    mode = st.selectbox(localization.tr("Payment mode", account.get("language_code", "en")), sorted(MODES), format_func=lambda v: localization.tr(v, account.get("language_code", "en")), key="manual_mode")
                    status = st.selectbox(localization.tr("Status", account.get("language_code", "en")), ["paid", "unpaid"], format_func=lambda v: localization.tr(v, account.get("language_code", "en")), key="manual_status")
                submitted = st.button(localization.tr("Save transaction", account.get("language_code", "en")), type="primary")
            if submitted:
                try:
                    result = bookkeeping_agent.save(dict(date=date_value.isoformat(), type=kind, party=party,
                        item=item, quantity=quantity, amount=amount, payment_mode=mode, status=status))
                    st.success(T('Saved transaction #{v0}', v0=result['transaction_id']))
                except (ValueError, sqlite3.Error) as exc:
                    show_error(exc)
    section(localization.tr("Transaction ledger", account.get("language_code", "en")), "Edit cells below, then save your changes")
    try:
        records = ledger()
        if records.empty:
            callout("Your ledger is empty. Import the sample CSV above to see the dashboard come to life.")
        else:
            editable = ["date", "type", "party", "item", "quantity", "amount", "payment_mode", "status"]
            edited = st.data_editor(records[["id"] + editable], column_config=column_config(["id"] + editable), disabled=["id"], hide_index=True,
                                    num_rows="fixed", width="stretch", key="ledger_editor")
            if st.button(T("Save table edits")):
                try:
                    before = records.set_index("id")
                    changed = []
                    for _, row in edited.iterrows():
                        old = before.loc[row["id"]]
                        if any(str(row[k]) != str(old[k]) for k in editable):
                            changed.append((int(row["id"]), validate_transaction(row.to_dict())))
                    for tx_id, record in changed:
                        update_transaction(tx_id, record)
                        audit("transaction_edit", str(tx_id), record)
                    st.success(T('Saved {v0} edited rows', v0=len(changed)))
                    if changed: st.rerun()
                except (ValueError, sqlite3.Error) as exc:
                    show_error(exc)
            with st.expander(T("Delete a transaction")):
                to_delete = st.selectbox(T("Transaction ID"), records["id"].astype(int).tolist(), key='loc_app.py_217')
                confirm = st.checkbox(T('I confirm deletion of transaction #{v0}', v0=to_delete), key=f"delete_{to_delete}")
                if st.button(T("Delete selected transaction"), disabled=not confirm):
                    try:
                        delete_transaction(to_delete)
                        audit("transaction_delete", str(to_delete), confirmation="confirmed")
                        st.success(T("Deleted"))
                        st.rerun()
                    except (ValueError, sqlite3.Error) as exc:
                        show_error(exc)
    except (ValueError, sqlite3.Error) as exc:
        show_error(exc)

elif page == "Finance questions":
    page_header("Ask fincopilot", "Ask about your money", "Speak or type a question. Every amount comes from the local ledger.")
    from services import advisor_ui
    advisor_ui.render(month_control('advisor_month'))
    with st.container(border=True):
        a, b = st.columns([1, 2], vertical_alignment="bottom")
        with a: month = month_control("question_month")
        with b: st.caption(T("Questions about monthly sales and spending use this selected month."))
        with st.expander(T("Cash balance for a daily briefing")):
            st.number_input(T("Current cash balance (₹)"), value=0.0, step=1000.0, key="briefing_opening_cash")
        audio = st.audio_input(T("Record a finance question"), key="question_audio")
        st.caption(T('Audio limit: 8 MiB and 60 seconds (WAV).'))
        if st.button(T("Transcribe question"), disabled=audio is None):
            try:
                original = voice_agent.transcript(audio)
                st.session_state['question_original_transcript'] = original
                st.session_state['question_review_text'] = original
            except Exception as exc:
                show_error(exc)
        if st.session_state.get('question_original_transcript'):
            st.caption(T('Original transcript: ') + st.session_state['question_original_transcript'])
        typed = st.text_area(T("Type or correct your question before submitting"), key='question_review_text', placeholder=T("How much do customers owe me?"))
        if st.button(T("Get answer"), disabled=not typed.strip(), type="primary"):
            try:
                transcript = typed.strip()
                response = orchestrator.question(transcript, month, st.session_state.get("briefing_opening_cash", 0.0))
                if st.session_state.get('question_original_transcript'):
                    audit('question_transcript_review', 'transcript reviewed', {'edited': st.session_state['question_original_transcript'] != transcript})
                st.session_state["question_response"] = {"transcript": transcript, "language_override": localized_answers.requested_language(transcript), **response}
                st.session_state.pop("question_audio_answer", None)
                st.session_state.pop("voice_reminder_edit", None)
            except Exception as exc:
                show_error(exc)
    st.caption(T("Try: What should I focus on today? · Which customers owe me the most? · Draft a reminder for Sharma Stores. · What was my total sales this month?"))
    if "question_response" in st.session_state:
        q = st.session_state["question_response"]
        section("Your answer")
        response_language = q.get('language_override') or account.get('language_code', 'en')
        displayed_answer, answer_language = localized_answers.render(q['intent'], q['result'], q['answer'], response_language)
        answer_box(displayed_answer)
        if answer_language != response_language:
            st.caption(localization.tr('answer_unavailable', response_language))
        if q["intent"] == "receivables_reminder" and q["result"].get("draft"):
            st.text_area(T("Review and edit the draft"), value=reminder_text(q["result"],response_language),
                         height=150, key="voice_reminder_edit_"+response_language)
            copy_message(st.session_state.get("voice_reminder_edit_"+response_language, reminder_text(q["result"],response_language)))
        if q["intent"] == "daily_briefing" and q["result"].get("alerts"):
            st.caption(T("Spoken answer covers only the highest-priority alerts. Open Today's Briefing for the full list."))
        with st.container(border=True):
            st.caption(T('YOU ASKED · {v0}', v0=q['transcript']))
            st.write(T("Detected topic:"), localized_answers.topic_label(q["intent"], language()))
            with st.expander(T("View the database result")):
                st.json(q["result"])
            voice_text = displayed_answer
            voice_key = "question"
            if q["intent"] == "monthly_sales" and answer_language == "en":
                from agents.sales_advisor import sales_voice_briefing
                full_voice = st.checkbox(
                    T("Read full explanation (takes longer)"),
                    value=False,
                    key="sales_full_voice"
                )
                if full_voice:
                    voice_key = "question_full"
                else:
                    voice_text = sales_voice_briefing(q["result"], q["answer"])
                    voice_key = "question_brief"
                    st.caption(T("Listen to a short briefing. Full analysis is above."))
            speech_player(voice_text, key=voice_key, language=answer_language)

elif page == "Voice transaction":
    page_header("Hands-free entry", "Add a transaction by voice", "Capture a command, correct the details and approve it before anything is saved.")
    st.markdown("".join('<span class="flow-step">'+T(step)+"</span>" for step in ["1 · Speak or type","2 · Review details","3 · Confirm"]), unsafe_allow_html=True)
    with st.container(border=True):
        audio = st.audio_input(T("Record a transaction command"), key="transaction_audio")
        st.caption(T('Audio limit: 8 MiB and 60 seconds (WAV).'))
        if st.button(T("Transcribe transaction"), disabled=audio is None):
            try:
                original = voice_agent.transcript(audio)
                st.session_state['transaction_original_transcript'] = original
                st.session_state['transaction_review_text'] = original
            except Exception as exc:
                show_error(exc)
        if st.session_state.get('transaction_original_transcript'):
            st.caption(T('Original transcript: ') + st.session_state['transaction_original_transcript'])
        typed = st.text_area(T("Type or correct your transaction before preparing"), key='transaction_review_text', placeholder=T("Add sale to Sharma Stores, 12000 rupees, cash, today"))
        if st.button(T("Prepare transaction"), disabled=not typed.strip(), type="primary"):
            try:
                transcript = typed.strip()
                st.session_state["proposal"] = voice_agent.propose(transcript)
                for field_key in list(st.session_state):
                    if field_key.startswith("proposal_field_"): st.session_state.pop(field_key,None)
                if st.session_state.get('transaction_original_transcript'):
                    audit('transaction_transcript_review', 'transcript reviewed', {'edited': st.session_state['transaction_original_transcript'] != transcript, 'proposal_id': st.session_state['proposal']['proposal_id']})
                st.session_state["proposal_transcript"] = transcript
                st.session_state.pop("reviewed", None)
                st.session_state.pop("readback_audio", None)
            except Exception as exc:
                show_error(exc)
    proposal = st.session_state.get("proposal")
    if proposal:
        section("Review the proposal")
        st.caption(T('TRANSCRIPT · {v0}', v0=st.session_state['proposal_transcript']))
        st.caption(T('Extraction confidence: {v0} · Proposal #{v1}', v0=format(proposal['confidence'], '.0%'), v1=proposal['proposal_id']))
        if proposal["confidence"] < .75:
            st.warning(T("The command was unclear. Correct every field before continuing."))
        f = proposal["fields"]
        with st.container(border=True):
            with st.container(key=f"proposal_{proposal['proposal_id']}", border=False):
                a, b = st.columns(2)
                with a:
                    kinds = [""] + sorted(TYPES)
                    kind = st.selectbox(T("Transaction type"), kinds, index=kinds.index(f.get("type")) if f.get("type") in TYPES else 0, format_func=lambda v, lang=language(): T(v,lang), key='proposal_field_336')
                    party = st.text_input(T("Party"), value=str(f.get("party") or ""), key='proposal_field_337')
                    amount = st.text_input(T("Amount (₹)"), value=str(f.get("amount") or ""), key='proposal_field_338')
                with b:
                    modes = [""] + sorted(MODES)
                    mode = st.selectbox(T("Payment mode"), modes, index=modes.index(f.get("payment_mode")) if f.get("payment_mode") in MODES else 0, format_func=lambda v, lang=language(): T(v,lang), key='proposal_field_341')
                    when = st.text_input(T("Date (YYYY-MM-DD)"), value=str(f.get("date") or ""), key='proposal_field_342')
                    item = st.text_input(T("Item / category (optional)"), value="", key='proposal_field_343')
                submitted = st.button(T("Review read-back"))
            if submitted:
                try:
                    status = "unpaid" if mode == "credit" else "paid"
                    record = validate_transaction(dict(type=kind, party=party, amount=amount, payment_mode=mode,
                                                       date=when, item=item, quantity=1, status=status))
                    st.session_state["reviewed"] = {"proposal_id": proposal["proposal_id"], "record": record}
                    st.session_state.pop("readback_audio", None)
                except ValueError as exc:
                    st.session_state.pop("reviewed", None)
                    st.warning(error_text(exc))
        reviewed = st.session_state.get("reviewed")
        if reviewed and reviewed["proposal_id"] == proposal["proposal_id"]:
            record = reviewed["record"]
            readback = localized_answers.readback(record, account.get('language_code', 'en'))
            section("Final confirmation")
            answer_box(readback)
            speech_player(readback, key="confirmation", language=account.get("language_code", "en"))
            if st.button(T("Confirm and save transaction"), type="primary"):
                try:
                    tx_id = voice_agent.confirm(proposal["proposal_id"], record)
                    st.session_state.pop("proposal", None)
                    st.session_state.pop("reviewed", None)
                    st.session_state.pop("readback_audio", None)
                    st.success(T('Confirmed and saved transaction #{v0}', v0=tx_id))
                except (ValueError, sqlite3.Error) as exc:
                    show_error(exc)
    else:
        callout("No transaction is saved automatically. A proposal appears here for review before you confirm it.")

elif page == "Cash-flow forecast":
    page_header("Planning", "Look four weeks ahead", "A simple cash estimate based on your last eight complete weeks of transactions.")
    with st.container(border=True):
        a, b = st.columns([1, 1.6], vertical_alignment="bottom")
        with a: opening = st.number_input(T("Opening cash balance (₹)"), value=50000.0, step=1000.0, key='loc_app.py_378')
        with b: late = st.toggle("Delay expected customer payments by 7 days")
        if st.button(T("Calculate estimate"), type="primary"):
            try:
                st.session_state["cash_forecast"] = cashflow_agent.projection(opening, late)
                st.session_state["cash_scenario"] = late
            except (ValueError, sqlite3.Error) as exc:
                show_error(exc)
    if "cash_forecast" in st.session_state:
        forecast = st.session_state["cash_forecast"]
        section("Projected cash position", "Late customer payments scenario" if st.session_state.get("cash_scenario") else "Moving-average baseline")
        a, b, c = st.columns(3)
        with a: metric("Projected inflows", money(forecast["projected_inflows"].sum()), "Next four weeks", "↗")
        with b: metric("Projected outflows", money(forecast["projected_outflows"].sum()), "Next four weeks", "↘")
        with c: metric("Closing cash", money(forecast.iloc[-1]["closing_cash"]), "End of week four", "₹")
        with st.container(border=True):
            st.subheader(T("Weekly closing balance"))
            st.line_chart(forecast.set_index("week")["closing_cash"], color="#596F9D", height=285)
        st.dataframe(display_frame(forecast), width="stretch", hide_index=True)
        st.caption(T("Estimate only. Unpaid credit entries are excluded until payment is recorded. The late-payment scenario shifts average customer receipts by one week; the last shifted receipt falls beyond this chart."))
    else:
        callout("Choose a starting balance and calculate to see projected inflows, outflows and closing cash.")

elif page == "GST invoices":
    from services.gst_ui import render
    render()

elif page == "GSTR-2B review":
    page_header("Offline comparison", "Review invoice differences", "Compare manually uploaded purchase and GSTR-2B records side by side.")
    st.warning(T("This reconciliation report is for review only. It does not determine ITC eligibility or file GST returns."))
    st.caption(T('CSV limit: 2 MiB, 1,000 rows and 256 characters per field.'))
    a, b = st.columns(2, gap="medium")
    with a:
        with st.container(border=True):
            st.subheader(T("01 · Purchase register"))
            left = st.file_uploader(T("Purchase register CSV"), type="csv", key="purchase_upload", label_visibility="collapsed")
    with b:
        with st.container(border=True):
            st.subheader("02 · GSTR-2B")
            right = st.file_uploader(T("GSTR-2B CSV"), type="csv", key="gstr_upload", label_visibility="collapsed")
    fuzzy = st.checkbox(T("Allow close invoice-number matching"), value=True, key='loc_app.py_417')
    tolerance = st.number_input(T("Allowed amount difference (₹)"), min_value=0.0, value=1.0, step=0.5,
                                help="Differences above this amount appear as value or tax mismatches.", key='loc_app.py_418')
    if st.button(T("Compare invoices"), disabled=not (left and right), type="primary"):
        st.session_state.pop('recon',None)
        try:
            summary, details = gst_agent.run(left, right, fuzzy, tolerance)
            st.session_state["recon"] = (summary, details)
        except Exception as exc:
            audit("reconciliation_run", "manual CSV files", {"category": "validation" if isinstance(exc, ValueError) else "operation"}, outcome="failed")
            show_error(exc)
    if "recon" in st.session_state:
        summary, details = st.session_state["recon"]
        section("Comparison summary")
        a, b, c, d = st.columns(4)
        with a: metric("Matched", summary["matched"], "Invoice pairs", "✓")
        with b: metric("Unmatched", summary["unmatched_invoices"], "Either file", "↔")
        with c: metric("Value mismatch", summary["value_mismatch"], "Paired invoices", "≠")
        with d: metric("Tax mismatch", summary["tax_mismatch"], "Paired invoices", "₹")
        st.caption(T('Possible duplicates: {v0} · Absolute taxable differences: {v1} · Absolute tax differences: {v2}', v0=summary['possible_duplicate'], v1=money(summary['taxable_difference_inr']), v2=money(summary['tax_difference_inr'])))
        section("Suppliers needing review", "Exceptions grouped by supplier GSTIN")
        suppliers = pd.DataFrame(summary["supplier_summary"])
        st.dataframe(display_frame(suppliers[suppliers.exceptions > 0]), width="stretch", hide_index=True)
        section("Exceptions", "Only rows requiring review appear below")
        exceptions = details[details.classification != "matched"]
        st.dataframe(display_frame(exceptions), width="stretch", hide_index=True)
        st.download_button(T("Download exception report CSV"), safe_csv_bytes(exceptions),
                           "gstr2b_exceptions.csv", "text/csv")
        st.caption(T("Review only. Suggested actions are checks for the uploaded source rows; no ITC decision or GST return is made."))

else:
    page_header("Activity", "Audit log", "A simple history of imports, questions, proposals and reviews.")
    st.dataframe(display_frame(audits()), width="stretch", hide_index=True)

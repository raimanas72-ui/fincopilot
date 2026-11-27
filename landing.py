"""Home page for the existing Streamlit finance workspace."""
from datetime import date
from html import escape

import streamlit as st

from agents.receivables_agent import customer_balances
from database import dashboard, latest_reconciliation, ledger
from agents.sales_advisor import money as indian_money
from services.home_copy import FEATURES, TEXT, HERO
from services.localization import code, tr


def _navigate(destination):
    """Change the existing sidebar radio before Streamlit rebuilds the page."""
    st.session_state["workspace_page"] = destination


def _money(amount):
    return indian_money(f"{amount:.0f}").rsplit(".", 1)[0]


def _tile(number, label, detail):
    st.markdown(
        f'<div class="home-stat"><div class="home-stat-number">{escape(str(number))}</div>'
        f'<div class="home-stat-label">{escape(label)}</div>'
        f'<div class="home-stat-detail">{escape(detail)}</div></div>',
        unsafe_allow_html=True,
    )


def _feature(kicker, title, description, destination, button_label):
    language = code(st.session_state.get('_account', {}).get('language_code'))
    kicker, title, description, button_label = FEATURES[language][destination]
    with st.container(border=True):
        st.markdown(
            f'<div class="home-feature-kicker">{escape(kicker)}</div>'
            f'<div class="home-feature-title">{escape(title)}</div>'
            f'<p class="home-feature-copy">{escape(description)}</p>',
            unsafe_allow_html=True,
        )
        st.button(button_label, key=f"home_{destination}",
                  on_click=_navigate, args=(destination,), use_container_width=True)


def render_home():
    """Render a data-aware introduction without changing the underlying pages."""
    language = code(st.session_state.get('_account', {}).get('language_code'))
    copy = TEXT[language]
    hero = HERO[language]
    hero_markup = """
    <style>
      .home-eyebrow {color:#24232A;font-size:.72rem;letter-spacing:.19em;
        font-weight:800;text-transform:uppercase;margin-bottom:1.2rem}
      .home-hero {background:linear-gradient(118deg,#E3EDF2 0%,#EEE8F5 100%);
        border-radius:20px;color:#24232A;padding:3.3rem 3.5rem 3.1rem;position:relative;
        overflow:hidden;min-height:350px;box-shadow:0 20px 55px rgba(42,35,52,.08)}
      .home-hero:after {content:"";position:absolute;width:440px;height:440px;border-radius:50%;
        right:-130px;top:-165px;border:1px solid rgba(255,255,255,.19);
        box-shadow:0 0 0 70px rgba(255,255,255,.035),0 0 0 140px rgba(255,255,255,.028)}
      .home-hero-content {position:relative;z-index:1;max-width:710px}
      .home-pill {display:inline-flex;align-items:center;gap:.5rem;border:1px solid #C8BDDA;
        border-radius:40px;padding:.4rem .85rem;color:#24232A;font-size:.76rem;font-weight:700;
        letter-spacing:.04em;background:rgba(255,255,255,.45)}
      .home-dot {width:7px;height:7px;border-radius:50%;background:#E3EDF2}
      .home-hero h1 {font-family:Georgia,"Nirmala UI",serif;color:#24232A;font-size:clamp(2rem,3.5vw,2.75rem);
        line-height:1.09;letter-spacing:-.065em;margin:1.65rem 0 1rem;font-weight:800}
      .home-hero h1 span {color:#51455F}
      .home-hero p {color:#24232A;font-size:1.06rem;max-width:540px;line-height:1.65;margin:0}
      .home-hero-note {color:#595865;font-size:.79rem;margin:1.8rem 0 0;position:relative;z-index:1}
      .home-section-head {display:flex;align-items:end;justify-content:space-between;margin:2.8rem 0 1.1rem}
      .home-section-head h2 {font-size:1.48rem;letter-spacing:-.04em;margin:0}
      .home-section-head span {font-size:.82rem;color:#595865}
      .home-stat {background:#fff;border:1px solid #D8DCE5;border-radius:17px;
        padding:1.2rem 1.3rem;min-height:137px;box-shadow:0 6px 22px rgba(42,35,52,.035)}
      .home-stat-number {font:800 clamp(1.4rem,2.4vw,2rem) system-ui,"Nirmala UI",sans-serif;
        color:#24232A;letter-spacing:-.05em;overflow-wrap:anywhere}
      .home-stat-label {font-size:.89rem;font-weight:700;color:#24232A;margin:.42rem 0 .18rem}
      .home-stat-detail {font-size:.76rem;color:#595865}
      .home-feature-kicker {font-size:.7rem;letter-spacing:normal;
        color:#24232A;font-weight:800;margin:.15rem 0 .85rem}
      .home-feature-title {font:800 1.24rem system-ui,"Nirmala UI",sans-serif;color:#24232A;
        letter-spacing:-.04em}
      .home-feature-copy {min-height:5.3rem;font-size:.87rem;color:#595865;
        line-height:1.6;margin:.7rem 0 .8rem}
      .home-guide {background:#EEE8F5;border:1px solid #D8DCE5;border-radius:19px;
        padding:1.5rem 1.65rem;color:#24232A}
      .home-guide strong {font:800 1.08rem system-ui,"Nirmala UI",sans-serif}
      .home-guide p {color:#595865;margin:.5rem 0 0;font-size:.89rem;line-height:1.6}
      .home-footer {border-top:1px solid #D8DCE5;margin-top:3rem;padding-top:1.2rem;
        color:#595865;font-size:.77rem}
      @media(max-width:700px) {
        .home-hero {padding:2.1rem 1.5rem 2.8rem;min-height:0;border-radius:20px}
        .home-section-head {display:block}
        .home-section-head span {display:block;margin-top:.35rem}
        .home-feature-copy {min-height:0}
      }
    </style>
    <div class="home-eyebrow">__WORKSPACE__</div>
    <section class="home-hero">
      <div class="home-hero-content">
        <div class="home-pill"><span class="home-dot"></span> __PILL__</div>
        <h1>__FIRST__<br><span>__SECOND__</span></h1>
        <p>__BODY__</p>
      </div>
      <div class="home-hero-note">__NOTE__</div>
    </section>
    """
    for marker, name in (('__WORKSPACE__','workspace'),('__PILL__','pill'),('__FIRST__','first'),('__SECOND__','second'),('__BODY__','body'),('__NOTE__','note')):
        hero_markup = hero_markup.replace(marker, escape(hero[name]))
    st.markdown(hero_markup, unsafe_allow_html=True)

    has_rows = False
    try:
        records = ledger()
        has_rows = not records.empty
        monthly = dashboard(date.today().strftime("%Y-%m")) if has_rows else None
        customers = customer_balances() if has_rows else None
        reconciliation = latest_reconciliation()
    except Exception as exc:
        st.error(f"Could not load your workspace: {exc}")
        records, monthly, customers, reconciliation = None, None, None, None

    with st.container(border=True):
        action1, action2, action3 = st.columns(3, gap="small")
        with action1:
            st.button(copy["overview"], key="home_hero_dashboard", type="primary",
                      on_click=_navigate, args=("Dashboard",), use_container_width=True)
        with action2:
            st.button(copy["priorities"], key="home_hero_briefing",
                      on_click=_navigate, args=("Today's Briefing",), use_container_width=True)
        with action3:
            st.button(copy["add"], key="home_hero_transactions",
                      on_click=_navigate, args=("Transactions",), use_container_width=True)

    st.markdown(f'<div class="home-section-head"><h2>{escape(copy["snapshot"] )}</h2><span>{escape(copy["snapshot_note"] )}</span></div>', unsafe_allow_html=True)
    col1, col2, col3, col4 = st.columns(4, gap="small")
    with col1:
        _tile(len(records) if records is not None else "—", tr("Transactions", language), copy["records"])
    with col2:
        _tile(_money(monthly["sales"]) if monthly else "—", copy["sales"], copy["calendar"])
    with col3:
        _tile(_money(monthly["dues"]) if monthly else "—", copy["dues"], copy["outstanding"])
    with col4:
        high = int((customers.risk_label == "High Risk").sum()) if customers is not None else "—"
        _tile(high, copy["risk"], copy["overdue"])

    if not has_rows:
        st.markdown(f'<div class="home-section-head"><h2>{escape(copy["start"] )}</h2></div>', unsafe_allow_html=True)
        st.markdown(f'<div class="home-guide"><strong>{escape(copy["first"])}</strong><p>{escape(copy["first_note"])}</p></div>', unsafe_allow_html=True)
        st.button(copy["open"], key="home_first_step", on_click=_navigate,
                  args=("Transactions",))
    elif reconciliation is None:
        st.info(hero["ready"])

    st.markdown(f'<div class="home-section-head"><h2>{escape(copy["tools"] )}</h2><span>{escape(copy["tools_note"] )}</span></div>', unsafe_allow_html=True)
    first = st.columns(3, gap="medium")
    with first[0]:
        _feature("01 / Prioritize", "Today's Briefing",
                 "Review overdue balances, possible shortfalls, expense spikes and invoice exceptions with traceable next steps.",
                 "Today's Briefing", "See today's briefing  →")
    with first[1]:
        _feature("02 / Follow up", "Receivables",
                 "See who owes you money, understand the aging rules and prepare a polite reminder you can review and copy.",
                 "Receivables", "Explore receivables  →")
    with first[2]:
        _feature("03 / Plan ahead", "Cash-flow forecast",
                 "Estimate the next four weeks from recorded cash movements and explore delayed customer payments.",
                 "Cash-flow forecast", "View cash outlook  →")

    second = st.columns(3, gap="medium")
    with second[0]:
        _feature("04 / Record", "Transactions",
                 "Import a ledger, add a transaction, correct an entry and keep all your records together.",
                 "Transactions", "Open transactions  →")
    with second[1]:
        _feature("05 / Review", "GSTR-2B review",
                 "Compare uploaded invoices, inspect supplier exceptions and download a review-only report.",
                 "GSTR-2B review", "Review invoices  →")
    with second[2]:
        _feature("06 / Ask", "Finance questions",
                 "Ask a focused question by typing or speaking. Voice features use locally configured speech tools.",
                 "Finance questions", "Ask a question  →")

    third = st.columns(2, gap="medium")
    with third[0]:
        _feature("07 / Capture", "Voice transaction",
                 "Prepare a transaction by voice or typed command, review every field and confirm before it enters the ledger.",
                 "Voice transaction", "Prepare a transaction  →")
    with third[1]:
        _feature("08 / Trace", "Audit log",
                 "Inspect a history of imports, proposals, confirmations and reviews in the local workspace.",
                 "Audit log", "View activity  →")

    st.markdown(f'<div class="home-footer">{escape(hero["footer"])}</div>', unsafe_allow_html=True)

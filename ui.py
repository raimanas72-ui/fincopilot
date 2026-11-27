from services.locale_runtime import T
"""Shared presentation components for the local Streamlit interface."""
from html import escape
import base64
import streamlit as st


def setup_theme():
    """Apply the shared blue visual system across pages."""
    st.markdown("""
    <style>
    :root {--ink:#24232A;--muted:#595865;--primary:#24232A;--hover:#4A4058;--line:#D8DCE5;--soft:#EEE8F5;--focus:#75628F;}
    html,body,[data-testid="stApp"] {font-family:system-ui,-apple-system,"Segoe UI","Nirmala UI",sans-serif;}
    [data-testid="stMainBlockContainer"] {max-width:1320px;padding-top:4rem;padding-bottom:3rem;}
    h1,h2,h3 {letter-spacing:-.025em;color:var(--ink);}
    [data-testid="stSidebar"] {background:#E3EDF2;}
    [data-testid="stSidebar"] [data-testid="stMarkdownContainer"] p,
    [data-testid="stSidebar"] label, [data-testid="stSidebar"] summary {color:#24232A;}
    [data-testid="stSidebar"] div[role="radiogroup"] label {padding:.5rem .75rem;border-radius:10px;margin:.12rem 0;}
    [data-testid="stSidebar"] div[role="radiogroup"] label:has(input:checked) {background:#DDD5ED;color:#24232A;font-weight:700;border-left:3px solid #75628F;}
    [data-testid="stSidebar"] div[role="radiogroup"] label:has(input:checked) p {color:#24232A;}
    .brand-sub,.side-foot {color:#595865;font-size:.79rem;line-height:1.5;}
    .side-foot {border-top:1px solid #D8DCE5;padding-top:1rem;}
    .page-kicker {font-size:.72rem;letter-spacing:.12em;font-weight:800;color:var(--primary);text-transform:uppercase;margin-bottom:.5rem;}
    .page-title {font-family:Georgia,"Nirmala UI",serif;font-size:clamp(2rem,3vw,2.65rem);font-weight:800;letter-spacing:-.04em;line-height:1.13;color:var(--ink);margin:0 0 .5rem;}
    .page-lede {color:var(--muted);font-size:.99rem;max-width:710px;margin:0 0 1.5rem;}
    .section-heading {font-size:1.13rem;font-weight:800;letter-spacing:-.025em;color:var(--ink);margin:1.5rem 0 .75rem;}
    .section-note {color:var(--muted);font-size:.84rem;margin:-.4rem 0 .75rem;}
    .metric-card {min-height:139px;border:1px solid var(--line);border-radius:14px;background:#fff;padding:1rem 1.25rem;box-shadow:0 4px 16px rgba(42,35,52,.05);}
    .metric-line {display:flex;justify-content:space-between;align-items:center;gap:.5rem;}
    .metric-label,.metric-caption {color:var(--muted);font-size:.8rem;}
    .metric-label {font-weight:700;}
    .metric-icon {background:var(--soft);color:var(--primary);width:30px;height:30px;border-radius:9px;display:flex;align-items:center;justify-content:center;font-weight:800;}
    .metric-value {font-size:clamp(1.45rem,2vw,2rem);font-weight:800;color:var(--ink);letter-spacing:-.04em;margin:.75rem 0 .2rem;overflow-wrap:anywhere;font-variant-numeric:tabular-nums;}
    .flow-step {display:inline-block;border-radius:99px;background:var(--soft);padding:.4rem .75rem;font-size:.75rem;font-weight:800;color:var(--primary);margin:0 .25rem .65rem 0;}
    .soft-callout,.answer-box {border:1px solid var(--line);border-radius:14px;background:var(--soft);padding:1rem 1.15rem;color:var(--ink);line-height:1.5;}
    .answer-box {font-weight:700;font-size:1.05rem;}
    [data-testid="stVerticalBlockBorderWrapper"] > div {border-color:var(--line);border-radius:14px;background:#fff;}
    button[kind="primary"],button[kind="primaryFormSubmit"] {background:#DDD5ED!important;color:#24232A!important;border:1px solid #C8BDDA!important;}
    button[kind="primary"] p,button[kind="primaryFormSubmit"] p {color:#24232A!important;}
    button[kind="primary"]:hover,button[kind="primaryFormSubmit"]:hover {background:#CFC3E2!important;}
    button[kind="primary"]:disabled,button[kind="primaryFormSubmit"]:disabled {background:#EBE8EF!important;color:#77717D!important;border-color:#D8DCE5!important;opacity:.65;}
    :focus-visible {outline:3px solid var(--focus);outline-offset:2px;}


    @media(max-width:700px) {[data-testid="stMainBlockContainer"] {padding-top:1.25rem;} .metric-card {min-height:115px;} .page-title {font-family:Georgia,"Nirmala UI",serif;font-size:2rem;}}
    @media(prefers-reduced-motion:reduce) {* {scroll-behavior:auto;transition:none!important;}}
    </style>
    """, unsafe_allow_html=True)


def brand():
    from branding import sidebar_logo
    sidebar_logo()


def page_header(kicker, title, subtitle):
    from services.localization import PAGE_COPY, code
    language = code(st.session_state.get('_account', {}).get('language_code'))
    route = st.session_state.get('workspace_page')
    kicker, title, subtitle = PAGE_COPY.get(language, {}).get(route, (kicker, title, subtitle))
    st.markdown(f'<div class="page-kicker">{escape(kicker)}</div><div class="page-title">{escape(T(title))}</div>'
                f'<div class="page-lede">{escape(subtitle)}</div>', unsafe_allow_html=True)


def section(title, note=None):
    st.markdown(f'<div class="section-heading">{escape(T(title))}</div>', unsafe_allow_html=True)
    if note:
        st.markdown(f'<div class="section-note">{escape(T(note))}</div>', unsafe_allow_html=True)


def metric(label, value, caption, symbol):
    st.markdown(f'''<div class="metric-card"><div class="metric-line"><span class="metric-label">{escape(T(label))}</span>
      <span class="metric-icon">{escape(symbol)}</span></div><div class="metric-value">{escape(str(value))}</div>
      <div class="metric-caption">{escape(T(caption))}</div></div>''', unsafe_allow_html=True)


def callout(text):
    st.markdown(f'<div class="soft-callout">{escape(T(text))}</div>', unsafe_allow_html=True)


def answer_box(text):
    st.markdown(f'<div class="answer-box">{escape(T(text))}</div>', unsafe_allow_html=True)


def copy_message(message):
    """Render a local clipboard button with a legacy browser fallback."""
    encoded = base64.b64encode(message.encode("utf-8")).decode("ascii")
    html = f'''<button id="copy" style="background:#DDD5ED;color:#24232A;border:1px solid #c4b8d5;border-radius:10px;
      padding:11px 18px;font:700 14px sans-serif;cursor:pointer">{escape(T('Copy message'))}</button>
      <span id="status" style="margin-left:12px;color:#24232A;font:13px sans-serif"></span>
      <script>
      const raw=Uint8Array.from(atob("{encoded}"),c=>c.charCodeAt(0));
      const value=new TextDecoder().decode(raw);
      document.getElementById('copy').onclick=async()=>{{
        try {{ await navigator.clipboard.writeText(value); }}
        catch(e) {{ const area=document.createElement('textarea'); area.value=value;
          document.body.appendChild(area); area.select(); document.execCommand('copy'); area.remove(); }}
        document.getElementById('status').textContent={__import__('json').dumps(T('Copied'))};
      }};
      </script>'''
    if hasattr(st, "iframe"):
        st.iframe(html, height=55)
    else:
        import streamlit.components.v1 as components
        components.html(html, height=55)

from services.locale_runtime import T, language, display_frame, column_config, error_text
"""Local account screens with a transient two-step signup."""
import streamlit as st
import time
from services import auth, auth_sessions, localization
from streamlit.runtime.scriptrunner import get_script_run_ctx

CATEGORIES = ['Grocery / kirana retail', 'Clothing and accessories', 'Electronics', 'Pharmacy and health', 'Home and household', 'Food and beverages', 'Other']
GOALS = ['Improve cash availability', 'Collect customer dues', 'Understand and improve profit', 'Grow sales', 'Keep accurate records']

def session_owner():
    context=get_script_run_ctx()
    if context is None or not context.session_id:raise PermissionError('Authentication session unavailable')
    return context.session_id

@st.fragment(run_every='30s')
def _expiry_monitor():
    account=st.session_state.get('_account')
    if account and (not isinstance(account,dict) or auth_sessions.validate(st.session_state.get('_session_token'),account.get('id'),session_owner()) is None):
        clear_session()
        st.session_state['_auth_notice']='Your session expired or is no longer valid. Please log in again.'
        st.rerun()

@st.fragment(run_every='30s')
def _signup_expiry_monitor():
    started=st.session_state.get('_signup_started')
    if started is not None and (time.monotonic()<started or time.monotonic()-started>=auth_sessions.IDLE_SECONDS):
        _reset_signup()
        st.session_state['_auth_view']='login'
        st.session_state['_auth_notice']='Signup expired. Please start again.'
        st.rerun()


def clear_session():
    account_id=auth_sessions.revoke(st.session_state.get('_session_token'),session_owner())
    proposal=st.session_state.get('proposal')
    cleanup_failed=False
    if account_id and isinstance(proposal,dict):
        try:
            ident=proposal.get('proposal_id')
            if isinstance(ident,int) and not isinstance(ident,bool) and ident>0:
                from database import connection
                with connection() as db:
                    db.execute("UPDATE voice_proposals SET confirmation_status='cancelled' WHERE id=? AND business_id=? AND confirmation_status='pending'",(ident,account_id))
        except Exception:
            cleanup_failed=True
    from services.business_context import set_business
    set_business(None)
    for key in list(st.session_state):
        del st.session_state[key]
    if cleanup_failed:st.session_state['_proposal_cleanup_failed']=True


def _reset_signup():
    st.session_state.pop('_signup_draft', None)
    st.session_state.pop('_signup_step', None)
    st.session_state.pop('_signup_started', None)
    for key in list(st.session_state):
        if key.startswith('signup_') or key.startswith('loc_services_auth_ui.py_9'):
            del st.session_state[key]


def _login_view(success=False):
    _reset_signup()
    st.session_state['_auth_view'] = 'login'
    if success:
        st.session_state['_signup_success'] = True
    st.rerun()


def _style():
    st.markdown('''<style>
    [data-testid="stAppViewContainer"] {background:linear-gradient(180deg,#F7F8FB 0%,#EEE8F5 55%,#E3EDF2 100%);color:#24232A;font-family:system-ui,-apple-system,"Segoe UI",sans-serif;}
    [data-testid="stMainBlockContainer"] {max-width:440px;padding:3.5rem 0 3rem;}
    [data-testid="stSidebar"], [data-testid="collapsedControl"] {display:none;}
    .st-key-auth_card {width:100%;color:#24232A;}
    .st-key-auth_card [data-testid="stVerticalBlock"] {gap:.75rem;}
    .st-key-auth_card [data-testid="stForm"] {border:0;padding:0;background:transparent;}
    .auth-brand {color:#24232A;font-size:1.38rem;font-weight:800;letter-spacing:-.045em;margin-bottom:1.4rem;}
    .st-key-auth_card h2, .st-key-auth_card h3 {font-family:Georgia,"Nirmala UI",serif;color:#24232A;letter-spacing:-.035em;font-size:2rem;line-height:1.15;}
    .st-key-auth_card [data-testid="stCaptionContainer"], .st-key-auth_card [data-testid="stCaptionContainer"] p {color:#595865!important;}
    .st-key-auth_card label {color:#24232A;font-size:.88rem;font-weight:600;}
    .st-key-auth_card [data-testid="stTextInputRootElement"], .st-key-auth_card [data-baseweb="select"] > div {
        min-height:54px;border-radius:14px;background:#fff;border:1px solid #D8DCE5;
        box-shadow:0 5px 18px rgba(42,35,52,.06);}
    .st-key-auth_card [data-testid="stTextInputField"] {min-height:52px;padding-left:15px;color:#24232A;}
    .st-key-auth_card [data-testid="stTextInputRootElement"]:focus-within, .st-key-auth_card [data-baseweb="select"]:focus-within {
        outline:3px solid #75628F;outline-offset:2px;}
    .st-key-auth_card button {min-height:48px;border-radius:13px;}
    .st-key-auth_card button[kind="primaryFormSubmit"], .st-key-auth_card button[kind="primary"] {
        min-height:52px;background:#DDD5ED;color:#24232A;border:1px solid #C8BDDA;font-weight:700;}
    .st-key-auth_card button[kind="primaryFormSubmit"]:hover, .st-key-auth_card button[kind="primary"]:hover {background:#CFC3E2;border-color:#B8AACF;color:#24232A;}
    .st-key-auth_card button:disabled {opacity:.55;}
    .st-key-auth_card button:focus-visible {outline:3px solid #75628F;outline-offset:2px;}
    .st-key-auth_footer {background:#EEE8F5;border-radius:16px;padding:1rem;text-align:center;}
    .st-key-auth_footer button {color:#24232A;border:0;background:transparent;font-weight:700;}
    @media(max-width:600px) {[data-testid="stMainBlockContainer"] {padding:4rem 22px 2.5rem;max-width:100%;}}
    @media(prefers-reduced-motion:reduce) {.st-key-auth_card * {scroll-behavior:auto;transition:none!important;}}
    </style>''', unsafe_allow_html=True)

def _login():
    st.subheader(T('Welcome back'))
    st.caption(T('Sign in to manage your shop.'))
    if st.session_state.pop('_signup_success', False):
        st.success(T('Account created. Log in to continue.'))
    with st.container(key='login', border=False):
        email = st.text_input(T('Email address'), type='email', autocomplete='email', key='loc_services_auth_ui.py_66')
        password = st.text_input(T('Password'), type='password', autocomplete='current-password', key='loc_services_auth_ui.py_67')
        if st.button(T('Log in'), type='primary', width='stretch'):
            with st.spinner(T('Signing in...')):
                account = auth.login(email, password)
            if account:
                clear_session()
                st.session_state['_account'] = account
                st.session_state['_session_token'] = auth_sessions.issue(account['id'],session_owner())
                st.session_state['workspace_page'] = 'Dashboard'
                st.rerun()
            st.session_state.pop('loc_services_auth_ui.py_67',None)
            st.error(T('Invalid email or password, or login temporarily unavailable.'))
    with st.container(key='auth_footer'):
        st.caption(T('New to FinCopilot?'))
        if st.button(T('Create an account'), width='stretch'):
            _reset_signup()
            st.session_state['_auth_view'] = 'signup'
            st.session_state['_signup_started'] = time.monotonic()
            st.rerun()


def _signup():
    step = st.session_state.get('_signup_step', 1)
    draft = st.session_state.get('_signup_draft', {})
    if step == 1:
        st.caption(T('Step 1 of 2'))
        st.subheader(T('Create your account'))
        with st.container(key='signup_identity', border=False):
            owner = st.text_input(T('Owner name'), value=draft.get('owner', ''), autocomplete='name', key='loc_services_auth_ui.py_92')
            email = st.text_input(T('Email address'), value=draft.get('email', ''), type='email', autocomplete='email', key='loc_services_auth_ui.py_93')
            password = st.text_input(T('Password'), type='password', autocomplete='new-password', key='loc_services_auth_ui.py_94')
            confirmation = st.text_input(T('Confirm password'), type='password', autocomplete='new-password', key='loc_services_auth_ui.py_95')
            st.caption(T('Use 12 to 1024 characters, including at least one letter and one number.'))
            if st.button(T('Continue'), type='primary', width='stretch'):
                try:
                    if password != confirmation:
                        raise ValueError('Passwords do not match.')
                    if not password and draft.get('password_hash') and str(email).strip().casefold()==draft.get('email'):
                        owner,email=auth.validate_identity(owner,email)
                        hashed=draft['password_hash']
                    else:
                        owner, email = auth.validate_credentials(owner, email, password)
                        hashed=auth.hash_signup_password(password)
                    st.session_state['_signup_draft'] = {**draft, 'owner': owner, 'email': email, 'password_hash': hashed}
                    for key in ('loc_services_auth_ui.py_94','loc_services_auth_ui.py_95'):
                        st.session_state.pop(key,None)
                    st.session_state['_signup_step'] = 2
                    st.rerun()
                except ValueError as exc:
                    st.error(error_text(exc))
        with st.container(key='auth_footer'):
            st.caption(T('Already have an account?'))
            if st.button(T('Back to login'), width='stretch'):
                _login_view()
    else:
        st.caption(T('Step 2 of 2'))
        st.subheader(T('Set up your shop'))
        shop = st.text_input(T('Shop name'), value=draft.get('shop', ''), key='signup_shop')
        category = st.selectbox(T('Retail category'), CATEGORIES, index=CATEGORIES.index(draft.get('category', CATEGORIES[0])), key='signup_category', format_func=lambda v, lang=st.session_state.get('_public_language','en'): T(v,lang))
        other = st.text_input(T('Please specify your category'), value=draft.get('other', ''), key='signup_other') if category == 'Other' else ''
        languages = ['English', 'Hindi', 'Kannada']
        language = st.selectbox(T('Preferred language'), languages, index=languages.index(draft.get('language', localization.NAMES[st.session_state.get('_public_language','en')])), key='signup_language')
        st.caption(T('Your preference controls interface text and spoken responses.'))
        goals = st.multiselect(T('Business goals (optional)'), GOALS, default=draft.get('goals', []), key='signup_goals', format_func=lambda v, lang=st.session_state.get('_public_language','en'): T(v,lang))
        create = st.button(T('Create account'), type='primary', width='stretch')
        go_back = st.button(T('Back'), width='stretch')
        st.session_state['_signup_draft'] = {**draft, 'shop': shop, 'category': category, 'other': other, 'language': language, 'goals': goals}
        if go_back:
            st.session_state['_signup_step'] = 1
            st.rerun()
        if create:
            try:
                actual_category = other.strip() if category == 'Other' else category
                if not shop.strip() or not actual_category:
                    raise ValueError('Enter a shop name and a retail category.')
                with st.spinner(T('Creating account...')):
                    auth.signup_prehashed(draft['owner'], draft['email'], draft['password_hash'], shop, actual_category, language, '; '.join(goals))
                _login_view(success=True)
            except ValueError as exc:
                st.error(error_text(exc))
        if st.button(T('Cancel and return to login'), width='stretch'):
            _login_view()


def gate():
    account = st.session_state.get('_account')
    token=st.session_state.get('_session_token')
    if account or token:
        account_id=account.get('id') if isinstance(account,dict) else None
        verified=auth_sessions.validate(token,account_id,session_owner(),touch=True) if account_id else None
        account=auth.account_by_id(verified) if verified else None
        if not account:
            clear_session()
            st.session_state['_auth_notice']='Your session expired or is no longer valid. Please log in again.'
            st.rerun()
        st.session_state['_account']=account
        st.sidebar.write(account['shop_name'] + (' (Demo)' if account['is_demo'] else ''))
        with st.sidebar.expander(localization.tr('Shop settings', account.get('language_code', 'en'))):
            language = st.selectbox(localization.tr('Preferred language', account.get('language_code', 'en')), ['English','Hindi','Kannada'], index=['English','Hindi','Kannada'].index(localization.NAMES[localization.code(account.get('language_code'))]), key='settings_language')
            st.caption(T('Your preference controls interface text and spoken responses.'))
            if st.button(localization.tr('Save language preference', account.get('language_code', 'en'))):
                from database import connection
                if auth_sessions.validate(token,account['id'],session_owner())!=account['id']:
                    clear_session();st.rerun()
                with connection() as db:
                    db.execute('UPDATE accounts SET language=?, language_code=? WHERE id=?', (language, localization.code(language), account['id']))
                account['language'] = language
                account['language_code'] = localization.code(language)
                for cache_key in list(st.session_state):
                    if cache_key.startswith('_speech_player_'):
                        del st.session_state[cache_key]
                st.rerun()
        if st.sidebar.button(localization.tr('Log out', account.get('language_code', 'en'))):
            clear_session()
            st.rerun()
        _expiry_monitor()
        return account
    started=st.session_state.get('_signup_started')
    if started is not None and (time.monotonic()<started or time.monotonic()-started>=auth_sessions.IDLE_SECONDS):
        _reset_signup();st.session_state['_auth_view']='login'
        st.session_state['_auth_notice']='Signup expired. Please start again.'
    elif started is not None:
        st.session_state['_signup_started']=time.monotonic()
        _signup_expiry_monitor()
    notice=st.session_state.pop('_auth_notice',None)
    if notice:st.info(notice)
    if st.session_state.pop('_proposal_cleanup_failed',False):st.warning('The session was cleared, but its pending proposal could not be cancelled in the database.')
    st.selectbox('Language / भाषा / ಭಾಷೆ', ['en','hi','kn'], key='_public_language', format_func=lambda x: {'en':'English','hi':'हिन्दी','kn':'ಕನ್ನಡ'}[x])
    _style()
    with st.container(key='auth_card'):
        from branding import login_logo
        login_logo()
        if st.session_state.get('_auth_view', 'login') == 'signup':
            _signup()
        else:
            _login()
    st.stop()

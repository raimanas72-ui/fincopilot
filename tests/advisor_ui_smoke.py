"""Isolated authenticated Streamlit advisor journey; no real accounts or records."""
import os
import sys
import tempfile
from pathlib import Path

ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
from streamlit.testing.v1 import AppTest

with tempfile.TemporaryDirectory() as tmp:
    os.environ['FINANCE_DB']=str(Path(tmp)/'test.db')
    import database
    from services import auth
    database.init_db(); auth.migrate()
    auth.signup('Synthetic Owner','synthetic@example.test','synthetic password 123','Synthetic Shop','Retail','English')
    app=AppTest.from_file(str(ROOT/'app.py'),default_timeout=30).run()
    app.text_input(key='loc_services_auth_ui.py_66').set_value('synthetic@example.test')
    app.text_input(key='loc_services_auth_ui.py_67').set_value('synthetic password 123')
    next(b for b in app.button if b.label=='Log in').click().run()
    assert not app.exception, [e.message for e in app.exception]
    app.session_state['proposal']={'proposal_id':123,'confidence':1.0,'fields':{}}
    app.sidebar.radio[0].set_value('Finance questions').run()
    next(b for b in app.button if b.label=='Start a new conversation').click().run()
    assert not app.exception, [e.message for e in app.exception]
    app.text_area(key='advisor_input').set_value('Can I afford equipment?').run()
    next(b for b in app.button if b.label=='Ask advisor').click().run()
    assert any('current available cash' in x.value for x in app.markdown)
    app.text_area(key='advisor_input').set_value('1000').run()
    next(b for b in app.button if b.label=='Ask advisor').click().run()
    assert any('committed to upcoming' in x.value for x in app.markdown)
    assert app.session_state['proposal']['proposal_id']==123
    ident=app.session_state['advisor_conversation_id']
    app.selectbox(key='settings_language').set_value('Hindi').run()
    next(b for b in app.button if b.label=='Save language preference').click().run()
    assert app.session_state['advisor_conversation_id']==ident
    assert app.session_state['proposal']['proposal_id']==123
    assert not app.exception,[e.message for e in app.exception]
    print('Authenticated advisor conversation, follow-up, language switch and pending proposal preservation passed.')

import os,sys,tempfile
from pathlib import Path
from streamlit.testing.v1 import AppTest
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
with tempfile.TemporaryDirectory() as tmp:
    os.environ['FINANCE_DB']=str(Path(tmp)/'test.db')
    import database
    from services import auth
    database.init_db();auth.migrate()
    auth.signup('Owner','lang@example.com','password 12345','Shop','Retail','English')
    app=AppTest.from_file(str(Path(__file__).resolve().parents[1]/'app.py'), default_timeout=30).run()
    next(x for x in app.text_input if x.label=='Email address').set_value('lang@example.com')
    next(x for x in app.text_input if x.label=='Password').set_value('password 12345')
    next(x for x in app.button if x.label=='Log in').click().run()
    assert not app.exception, [x.message for x in app.exception]
    app.session_state['proposal']={'proposal_id':123,'fields':{'party':'Example'},'confidence':0.9}
    next(x for x in app.sidebar.selectbox if x.label=='Preferred language').set_value('Kannada').run()
    next(x for x in app.sidebar.button if x.label=='Save language preference').click().run()
    assert not app.exception, [x.message for x in app.exception]
    assert app.session_state['_account']['language_code']=='kn'
    assert app.session_state['proposal']['proposal_id']==123
    assert 'ಡ್ಯಾಶ್‌ಬೋರ್ಡ್' in app.sidebar.radio[0].options
    print('Language change updates navigation and preserves pending proposal.')

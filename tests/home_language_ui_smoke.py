import os,sys,tempfile
from pathlib import Path
from streamlit.testing.v1 import AppTest
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
with tempfile.TemporaryDirectory() as tmp:
    os.environ['FINANCE_DB']=str(Path(tmp)/'test.db')
    import database
    from services import auth
    from services.home_copy import FEATURES, TEXT, HERO
    database.init_db();auth.migrate()
    auth.signup('Owner','home@example.com','password 12345','Shop','Retail','English')
    app=AppTest.from_file(str(Path(__file__).resolve().parents[1]/'app.py'),default_timeout=30).run()
    next(x for x in app.text_input if x.label=='Email address').set_value('home@example.com')
    next(x for x in app.text_input if x.label=='Password').set_value('password 12345')
    next(x for x in app.button if x.label=='Log in').click().run()
    assert not app.exception, [x.message for x in app.exception]
    app.sidebar.radio[0].set_value('Home').run()
    app.session_state['pending_test'] = 'unchanged'
    next(x for x in app.sidebar.selectbox if x.key == 'settings_language').set_value('Kannada').run()
    next(x for x in app.sidebar.button if x.label == 'Save language preference').click().run()
    assert app.session_state['pending_test'] == 'unchanged'
    assert not app.exception, [x.message for x in app.exception]
    texts='\n'.join(x.value for x in app.markdown)
    for feature in FEATURES['kn'].values():
        assert feature[1] in texts and feature[2] in texts,feature
        assert any(b.label == feature[3] for b in app.button),feature[3]
    assert TEXT['kn']['tools'] in texts and HERO['kn']['first'] in texts
    assert set(FEATURES['en'])==set(FEATURES['hi'])==set(FEATURES['kn'])
    assert set(TEXT['en'])==set(TEXT['hi'])==set(TEXT['kn'])
    assert set(HERO['en'])==set(HERO['hi'])==set(HERO['kn'])
    next(x for x in app.sidebar.selectbox if x.key == 'settings_language').set_value('Hindi').run()
    next(x for x in app.sidebar.button if x.label == 'ಭಾಷೆ ಉಳಿಸಿ').click().run()
    texts='\n'.join(x.value for x in app.markdown)
    for feature in FEATURES['hi'].values():
        assert feature[1] in texts and feature[2] in texts
        assert any(b.label == feature[3] for b in app.button)
    print('Live Kannada/Hindi home language switching and translation-key parity passed.')

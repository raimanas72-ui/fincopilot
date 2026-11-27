import os
import sys
import tempfile
from pathlib import Path
from streamlit.testing.v1 import AppTest
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

with tempfile.TemporaryDirectory() as tmp:
    os.environ['FINANCE_DB'] = str(Path(tmp)/'app.db')
    import database
    from services import auth
    database.init_db()
    auth.migrate()
    auth.signup('Owner','tour@example.com','secure password 123','Shop','Retail','English')
    app = AppTest.from_file(str(Path(__file__).resolve().parents[1]/'app.py'),default_timeout=30).run()
    def button(name): return next(b for b in app.button if b.label == name)
    def login():
        next(x for x in app.text_input if x.label == 'Email address').set_value('tour@example.com')
        next(x for x in app.text_input if x.label == 'Password').set_value('secure password 123')
        button('Log in').click().run()
        assert not app.exception, [x.message for x in app.exception]
    login()
    assert any('Welcome to FinCopilot' == x.value for x in app.subheader)
    button('Start tour').click().run()
    assert app.sidebar.radio[0].value == 'Dashboard'
    button('Next').click().run()
    assert any('Step 2 of 9' in x.value for x in app.caption)
    button('Back').click().run()
    assert any('Step 1 of 9' in x.value for x in app.caption)
    for _ in range(3): button('Next').click().run()
    assert app.sidebar.radio[0].value == 'Transactions'
    next(b for b in app.sidebar.button if b.label == 'Log out').click().run()
    login()
    assert any('Continue your tour' == x.value for x in app.subheader)
    button('Resume').click().run()
    assert any('Step 4 of 9' in x.value for x in app.caption)
    for _ in range(5): button('Next').click().run()
    assert any('Step 9 of 9' in x.value for x in app.caption)
    button('Done').click().run()
    assert not any('Step 9 of 9' in x.value for x in app.caption)
    next(b for b in app.sidebar.button if b.label == 'Take a tour').click().run()
    button('Skip tour').click().run()
    assert not app.exception, [x.message for x in app.exception]
    next(b for b in app.sidebar.button if b.label == 'Log out').click().run()
    login()
    assert not any(x.value in ('Welcome to FinCopilot','Continue your tour') for x in app.subheader)
    print('Invitation, navigation, resume, completion, replay and skip passed.')

import os
import sqlite3
from contextlib import closing
import tempfile
from pathlib import Path
from streamlit.testing.v1 import AppTest

with tempfile.TemporaryDirectory() as temp:
    os.environ['FINANCE_DB'] = str(Path(temp)/'app.db')
    app = AppTest.from_file(str(Path(__file__).resolve().parents[1]/'app.py'), default_timeout=30).run()
    def button(label): return next(x for x in app.button if x.label == label)
    def inp(label, value): next(x for x in app.text_input if x.label == label).set_value(value)
    assert not app.exception and not app.sidebar.radio
    button('Create an account').click().run()
    assert any('Step 1 of 2' in x.value for x in app.caption)
    inp('Owner name','Test Owner')
    inp('Email address','owner@example.com')
    inp('Password','password for testing 123')
    inp('Confirm password','different password 123')
    button('Continue').click().run()
    assert any('Passwords do not match' in x.value for x in app.error)
    inp('Confirm password','password for testing 123')
    button('Continue').click().run()
    assert not app.exception, [x.message for x in app.exception]
    assert any('Step 2 of 2' in x.value for x in app.caption)
    assert 'password' not in app.session_state['_signup_draft']
    assert 'confirmation' not in app.session_state['_signup_draft']
    assert 'loc_services_auth_ui.py_94' not in app.session_state
    assert 'loc_services_auth_ui.py_95' not in app.session_state
    inp('Shop name','Test Shop')
    next(x for x in app.selectbox if x.label == 'Retail category').set_value('Other').run()
    inp('Please specify your category','Specialty retail')
    next(x for x in app.multiselect if x.label == 'Business goals (optional)').set_value(['Grow sales'])
    button('Back').click().run()
    assert next(x for x in app.text_input if x.label == 'Owner name').value == 'Test Owner'
    button('Continue').click().run()
    assert next(x for x in app.text_input if x.label == 'Shop name').value == 'Test Shop'
    assert next(x for x in app.text_input if x.label == 'Please specify your category').value == 'Specialty retail'
    button('Create account').click().run()
    assert not app.exception, [x.message for x in app.exception]
    assert any('Account created' in x.value for x in app.success)
    assert '_signup_draft' not in app.session_state
    with closing(sqlite3.connect(Path(temp)/'app.db')) as db:
        row = db.execute('SELECT category,goals FROM accounts WHERE email=?', ('owner@example.com',)).fetchone()
        assert row == ('Specialty retail','Grow sales')
        assert db.execute('SELECT COUNT(*) FROM accounts').fetchone()[0] == 1
    inp('Email address','owner@example.com')
    inp('Password','incorrect password')
    button('Log in').click().run()
    assert not app.exception and not app.sidebar.radio
    assert any('Invalid email or password' in e.value for e in app.error)
    assert 'loc_services_auth_ui.py_67' not in app.session_state
    inp('Password','password for testing 123')
    button('Log in').click().run()
    assert not app.exception, [x.message for x in app.exception]
    assert app.sidebar.radio[0].value == 'Dashboard'
    from services import auth_sessions
    token = app.session_state['_session_token']
    with closing(sqlite3.connect(Path(temp)/'app.db')) as db:
        cur=db.execute("INSERT INTO voice_proposals(business_id,transcript,parsed_fields,confidence) VALUES(?,?,?,?)",(app.session_state['_account']['id'],'fictional','{}',1.0))
        proposal_id=cur.lastrowid;db.commit()
    app.session_state['proposal']={'proposal_id':proposal_id,'sensitive':'fictional'}
    app.session_state['reviewed']={'sensitive':'fictional'}
    app.session_state['_speech_player_sample']={'audio':b'fictional'}
    with auth_sessions._lock:
        identity,owner,_ = auth_sessions._sessions[token]
        auth_sessions._sessions[token]=(identity,owner,auth_sessions.time.monotonic()-auth_sessions.IDLE_SECONDS-1)
    app.run()
    assert not app.exception and not app.sidebar.radio
    assert all(k not in app.session_state for k in ('proposal','reviewed','_speech_player_sample','_account'))
    with closing(sqlite3.connect(Path(temp)/'app.db')) as db:
        assert db.execute('SELECT confirmation_status FROM voice_proposals WHERE id=?',(proposal_id,)).fetchone()[0]=='cancelled'
    inp('Email address','owner@example.com')
    inp('Password','password for testing 123')
    button('Log in').click().run()
    assert app.sidebar.radio[0].value == 'Dashboard'
    stale = app.session_state['_session_token']
    with closing(sqlite3.connect(Path(temp)/'app.db')) as db:
        cur=db.execute("INSERT INTO voice_proposals(business_id,transcript,parsed_fields,confidence) VALUES(?,?,?,?)",(app.session_state['_account']['id'],'fictional','{}',1.0))
        logout_proposal=cur.lastrowid;db.commit()
    app.session_state['proposal']={'proposal_id':logout_proposal}
    app.session_state['sensitive_test'] = 'private'
    next(x for x in app.sidebar.button if x.label == 'Log out').click().run()
    assert not app.exception and not app.sidebar.radio
    assert 'sensitive_test' not in app.session_state
    assert stale not in auth_sessions._sessions
    with closing(sqlite3.connect(Path(temp)/'app.db')) as db:
        assert db.execute('SELECT confirmation_status FROM voice_proposals WHERE id=?',(logout_proposal,)).fetchone()[0]=='cancelled'
    # A fabricated account cannot establish a session; a token from a different
    # connection is not accepted and is not revoked on that connection's behalf.
    foreign=auth_sessions.issue('fictional-other-account','fictional-other-connection')
    app.session_state['_account']={'id':'fictional-other-account'}
    app.session_state['_session_token']=foreign
    app.run()
    assert not app.exception and not app.sidebar.radio
    assert foreign in auth_sessions._sessions
    auth_sessions.revoke(foreign,'fictional-other-connection')
    button('Create an account').click().run()
    inp('Owner name','Draft Owner');inp('Email address','draft@example.com')
    inp('Password','draft password 123');inp('Confirm password','draft password 123')
    button('Continue').click().run()
    app.session_state['_signup_started']=auth_sessions.time.monotonic()-auth_sessions.IDLE_SECONDS-1
    app.run()
    assert not app.exception and '_signup_draft' not in app.session_state
    assert not any(k in app.session_state for k in ('loc_services_auth_ui.py_94','loc_services_auth_ui.py_95'))
    print('Two-step signup, validation, Back, login and logout passed.')

import os
import sys
import tempfile
from pathlib import Path
from streamlit.testing.v1 import AppTest
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

with tempfile.TemporaryDirectory() as tmp:
    os.environ['FINANCE_DB'] = str(Path(tmp) / 'app.db')
    import database
    from services import auth
    database.init_db()
    auth.migrate()
    auth.signup('Test owner','test@example.com','a long test password 123','Test shop','Retail','English','Cash')
    app = AppTest.from_file(str(Path(__file__).resolve().parents[1] / 'app.py'), default_timeout=30).run()
    next(x for x in app.text_input if x.label == 'Email address').set_value('test@example.com')
    next(x for x in app.text_input if x.label == 'Password').set_value('a long test password 123')
    next(x for x in app.button if x.label == 'Log in').click().run()
    assert not app.exception, [e.message for e in app.exception]
    app.sidebar.radio[0].set_value('GST invoices').run()
    assert not app.exception, [e.message for e in app.exception]
    assert any('GST invoices' in x.value for x in app.header)
    print('Authenticated home and GST invoice page rendered with an isolated database.')

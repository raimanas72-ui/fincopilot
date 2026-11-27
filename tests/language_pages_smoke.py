import os,sys,tempfile
from pathlib import Path
from streamlit.testing.v1 import AppTest
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
with tempfile.TemporaryDirectory() as tmp:
    os.environ['FINANCE_DB']=str(Path(tmp)/'pages.db')
    import database
    from services import auth
    database.init_db();auth.migrate()
    auth.signup('Owner','pages@example.com','password 12345','Shop','Retail','Kannada')
    app=AppTest.from_file(str(Path(__file__).resolve().parents[1]/'app.py'),default_timeout=30).run()
    next(x for x in app.text_input if x.label=='Email address').set_value('pages@example.com')
    next(x for x in app.text_input if x.label=='Password').set_value('password 12345')
    next(x for x in app.button if x.label=='Log in').click().run()
    assert not app.exception,[x.message for x in app.exception]
    for route in ['Home','Dashboard',"Today's Briefing",'Receivables','Transactions','Finance questions','Voice transaction','Cash-flow forecast','GSTR-2B review','GST invoices','Audit log']:
        app.sidebar.radio[0].set_value(route).run()
        assert not app.exception,(route,[x.message for x in app.exception])
        print('Rendered:',route)

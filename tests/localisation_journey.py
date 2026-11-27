"""Isolated three-language UI integration. LLM result is injected, not a live model test."""
import os,sys,tempfile
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from streamlit.testing.v1 import AppTest
from services.locale_runtime import T
with tempfile.TemporaryDirectory() as tmp:
 os.environ['FINANCE_DB']=str(Path(tmp)/'journey.db')
 import database
 from services import auth
 database.init_db();auth.migrate()
 for lang,name in [('en','English'),('hi','Hindi'),('kn','Kannada')]:
  app=AppTest.from_file(str(Path(__file__).resolve().parents[1]/'app.py'),default_timeout=30).run()
  app.selectbox(key='_public_language').set_value(lang).run()
  def button(label):return next(x for x in app.button if x.label==T(label,lang))
  def field(label,value):next(x for x in app.text_input if x.label==T(label,lang)).set_value(value)
  button('Create an account').click().run()
  field('Owner name','Synthetic Owner');field('Email address',lang+'@example.com');field('Password','password testing 123');field('Confirm password','password testing 123')
  button('Continue').click().run();field('Shop name','Synthetic '+lang);button('Create account').click().run()
  assert not app.exception,[e.message for e in app.exception]
  field('Email address',lang+'@example.com');field('Password','password testing 123');button('Log in').click().run()
  assert app.session_state['_account']['language_code']==lang
  for page in ['Dashboard','Transactions','Receivables','Finance questions','Voice transaction',"Today's Briefing",'Cash-flow forecast','GSTR-2B review','GST invoices','Audit log','Home']:
   app.sidebar.radio[0].set_value(page).run();assert not app.exception,(lang,page,[e.message for e in app.exception])
  app.sidebar.radio[0].set_value('Voice transaction').run()
  app.session_state['proposal']={'proposal_id':777,'confidence':0.9,'fields':{'type':'sale','party':'Synthetic Shop','amount':1234.50,'payment_mode':'cash','date':'2026-11-26'}}
  app.session_state['proposal_transcript']='Synthetic transaction for isolated UI review';app.run()
  field('Party','Edited synthetic shop');app.run()
  other='Kannada' if lang!='kn' else 'Hindi'
  app.selectbox(key='settings_language').set_value(other).run()
  next(x for x in app.button if x.label==T('Save language preference',lang)).click().run()
  assert app.text_input(key='proposal_field_337').value=='Edited synthetic shop'
  assert app.session_state['proposal']['proposal_id']==777
  switched='kn' if other=='Kannada' else 'hi'
  next(x for x in app.button if x.label==T('Review read-back',switched)).click().run()
  assert not app.exception,[e.message for e in app.exception]
  assert app.session_state['reviewed']['record']['party']=='Edited synthetic shop'
  app.sidebar.radio[0].set_value('Finance questions').run()
  app.session_state['question_response']={'intent':'monthly_sales','result':{'sales_inr':1234.5,'month':'2026-11'},'answer':'Sales were ₹1,234.50.','transcript':'synthetic question','language_override':None};app.run()
  assert any('₹1,234.50' in x.value for x in app.markdown)
  next(x for x in app.sidebar.button if x.label==T('Log out',switched)).click().run()
  assert '_account' not in app.session_state
  next(x for x in app.text_input if x.label=='Email address').set_value(lang+'@example.com')
  next(x for x in app.text_input if x.label=='Password').set_value('password testing 123')
  next(x for x in app.button if x.label=='Log in').click().run()
  assert app.session_state['_account']['language_code']==switched
  print(lang,'signup, pages, proposal editing/language preservation, review, injected financial result, logout/login PASS')

"""Local-only two-browser-context smoke check against a synthetic app copy."""
import json
import os
import shutil
import subprocess
import sys
import tempfile
import time
import urllib.request
from pathlib import Path
from websockets.sync.client import connect

ROOT = Path(__file__).resolve().parents[1]
CHROME = Path(r'C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe')
PORT, DEBUG = 8599, 9239

def wait_for(fn, timeout=40):
    end = time.monotonic() + timeout
    while time.monotonic() < end:
        try:
            value = fn()
            if value: return value
        except (OSError, ValueError, KeyError): pass
        time.sleep(.25)
    raise TimeoutError('Expected synthetic browser state was not reached')

class CDP:
    def __init__(self, url=None, browser=None, session=None):
        self.ws = browser.ws if browser else connect(url, max_size=4*1024*1024, legacy=True)
        self.ident = 0; self.session = session
    def call(self, method, params=None):
        self.ident += 1; ident = self.ident
        request={'id':ident,'method':method,'params':params or {}}
        if self.session: request['sessionId']=self.session
        self.ws.send(json.dumps(request))
        while True:
            msg = json.loads(self.ws.recv(timeout=20))
            if msg.get('id') == ident:
                if 'error' in msg: raise RuntimeError('Browser protocol error: '+msg['error']['message'])
                return msg.get('result', {})
    def js(self, expr):
        result = self.call('Runtime.evaluate', {'expression':expr,'returnByValue':True})
        if 'exceptionDetails' in result: raise RuntimeError('Browser JavaScript failed')
        return result.get('result', {}).get('value')
    def has(self, value): return bool(self.js('document.body.innerText.includes('+json.dumps(value)+')'))
    def button(self, label):
        expr = "(()=>{let b=[...document.querySelectorAll('button')].find(x=>x.innerText.trim()==="+json.dumps(label)+");if(!b)return false;b.click();return true})()"
        if not self.js(expr): raise RuntimeError('Synthetic button not found: '+label)
    def input(self, index, value):
        if not self.js("(()=>{let e=document.querySelectorAll('input')["+str(index)+"];if(!e)return false;e.focus();return true})()"): raise RuntimeError('Synthetic input unavailable')
        self.call('Input.insertText', {'text':value})
        time.sleep(1)
    def select_page(self, label):
        expr="(()=>{let e=[...document.querySelectorAll('label')].find(x=>x.innerText.trim()==="+json.dumps(label)+");if(!e)return false;e.click();return true})()"
        if not self.js(expr): raise RuntimeError('Synthetic navigation not found: '+label)
        time.sleep(1)

def main():
    if not CHROME.exists(): raise RuntimeError('Chrome executable unavailable')
    with tempfile.TemporaryDirectory(prefix='fincopilot-live-', ignore_cleanup_errors=True) as temp:
        root=Path(temp); app=root/'app'; app.mkdir()
        for file in ROOT.glob('*.py'): shutil.copy2(file,app/file.name)
        for name in ('agents','services','utils','.streamlit'):
            shutil.copytree(ROOT/name,app/name,ignore=shutil.ignore_patterns('__pycache__','*.pyc'))
        (app/'data').mkdir()
        shutil.copytree(ROOT/'data'/'gst',app/'data'/'gst')
        sessions=app/'services'/'auth_sessions.py'
        sessions.write_text(sessions.read_text(encoding='utf-8').replace('IDLE_SECONDS = 30 * 60','IDLE_SECONDS = 25'),encoding='utf-8')
        env=os.environ.copy(); env['FINANCE_DB']=str(root/'synthetic.db'); env['PYTHONPATH']=str(app)
        seed="""import database
from services import auth
from services.business_context import set_business
database.init_db();auth.migrate()
for n in ('A','B'):
 i=auth.signup('Owner '+n,n.lower()+'@example.test','synthetic password 123','Synthetic Shop '+n,'Retail','English')
 set_business(i)
 database.insert_transaction({'date':'2026-11-10','type':'sale','party':'Private marker '+n,'item':'Fictional','quantity':1,'amount':123 if n=='A' else 456,'payment_mode':'cash','status':'paid'})
 database.audit('synthetic_event_'+n)
"""
        subprocess.run([sys.executable,'-c',seed],cwd=app,env=env,check=True,stdout=subprocess.DEVNULL)
        flags=getattr(subprocess,'CREATE_NO_WINDOW',0)
        server_log=(root/'server.log').open('w',encoding='utf-8')
        server=subprocess.Popen([sys.executable,'-m','streamlit','run','app.py','--server.port',str(PORT),'--server.headless','true'],cwd=app,env=env,stdout=server_log,stderr=server_log,creationflags=flags)
        chrome=None
        chrome_log=(root/'chrome.log').open('w',encoding='utf-8')
        try:
            wait_for(lambda:urllib.request.urlopen(f'http://127.0.0.1:{PORT}/_stcore/health',timeout=1).status==200)
            from urllib.error import HTTPError
            request=urllib.request.Request(f'http://127.0.0.1:{PORT}/_stcore/upload_file/fake/fake',data=b'',headers={'Origin':'http://hostile.invalid'},method='PUT')
            try:
                with urllib.request.urlopen(request,timeout=3) as response: print('Cross-origin unauthenticated upload HTTP status:',response.status)
            except HTTPError as exc: print('Cross-origin unauthenticated upload HTTP status:',exc.code)
            try:
                with connect(f'ws://127.0.0.1:{PORT}/_stcore/stream',origin='http://hostile.invalid',open_timeout=4,proxy=None):
                    print('Hostile-origin WebSocket: unexpectedly accepted')
            except Exception as exc:
                print('Hostile-origin WebSocket rejected:',type(exc).__name__)
            chrome=subprocess.Popen([str(CHROME),'--headless=new','--disable-gpu','--in-process-gpu','--no-first-run','--remote-allow-origins=*',f'--remote-debugging-port={DEBUG}',f'--user-data-dir={root / "chrome-profile"}','about:blank'],stdout=subprocess.DEVNULL,stderr=chrome_log,creationflags=flags)
            version=wait_for(lambda:json.load(urllib.request.urlopen(f'http://127.0.0.1:{DEBUG}/json/version',timeout=1)))
            browser=CDP(version['webSocketDebuggerUrl']); pages=[]
            for _ in range(2):
                ctx=browser.call('Target.createBrowserContext')['browserContextId']
                target=browser.call('Target.createTarget',{'url':f'http://127.0.0.1:{PORT}','browserContextId':ctx})['targetId']
                session=browser.call('Target.attachToTarget',{'targetId':target,'flatten':True})['sessionId']
                pages.append(CDP(browser=browser,session=session))
            for page,letter in zip(pages,('a','b')):
                wait_for(lambda:page.has('Welcome back'))
                page.input(0,letter+'@example.test'); page.input(1,'synthetic password 123'); page.button('Log in')
                wait_for(lambda:page.has('Synthetic Shop '+letter.upper()))
            a,b=pages
            assert not a.has('Synthetic Shop B') and not b.has('Synthetic Shop A')
            for p,own,other in ((a,'A','B'),(b,'B','A')):
                p.select_page('Transactions')
                wait_for(lambda:p.has('Private marker '+own))
                assert not p.has('Private marker '+other)
                p.select_page('Audit log'); wait_for(lambda:p.has('synthetic_event_'+own))
                assert not p.has('synthetic_event_'+other)
            b.button('Log out'); wait_for(lambda:b.has('Welcome back'))
            assert a.has('Synthetic Shop A')
            time.sleep(26)
            a.select_page('Dashboard'); wait_for(lambda:a.has('Welcome back'))
            print('PASS: two independent browser contexts, synthetic login, separate transactions and audits, logout isolation and shortened 25-second idle expiry.')
            print('NOT COVERED LIVE: guessed IDs, uploads, conversations, audio and GST; use the separate synthetic API and regression checks.')
        except Exception:
            print('Chrome exit status:', chrome.poll() if chrome else 'not started')
            chrome_log.flush()
            print('Chrome diagnostic tail:', (root/'chrome.log').read_text(encoding='utf-8',errors='replace')[-1200:])
            server_log.flush()
            print('Synthetic server diagnostic tail:', (root/'server.log').read_text(encoding='utf-8',errors='replace')[-2000:])
            if 'pages' in locals() and pages:
                try: print('Synthetic browser page:',pages[0].js('document.body.innerText').strip()[:1000])
                except Exception: pass
            raise
        finally:
            for proc in (chrome,server):
                if proc and proc.poll() is None:
                    proc.terminate()
                    try:proc.wait(timeout=10)
                    except subprocess.TimeoutExpired:proc.kill();proc.wait()
            chrome_log.close()
            server_log.close()

if __name__=='__main__':main()

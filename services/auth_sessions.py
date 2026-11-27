"""Process-local, revocable authenticated sessions for the local Streamlit app."""
import secrets
import threading
import time

IDLE_SECONDS = 30 * 60
_sessions = {}
_lock = threading.RLock()

def issue(account_id, owner):
    if not isinstance(account_id,str) or not account_id or not isinstance(owner,str) or not owner:raise ValueError('Invalid account or session')
    token=secrets.token_urlsafe(32); now=time.monotonic()
    with _lock:
        for key,(_,_,last) in list(_sessions.items()):
            if now-last>=24*60*60: _sessions.pop(key,None)
        _sessions[token]=(account_id,owner,now)
    return token

def validate(token, expected_id=None, owner=None, touch=False):
    if not isinstance(token,str) or not token:return None
    now=time.monotonic()
    with _lock:
        session=_sessions.get(token)
        if session is None:return None
        account_id,session_owner,last=session
        if now<last or now-last>=IDLE_SECONDS:
            return None
        if owner!=session_owner or (expected_id is not None and expected_id!=account_id):return None
        if touch:_sessions[token]=(account_id,session_owner,now)
        return account_id

def revoke(token, owner):
    if isinstance(token,str):
        with _lock:
            session=_sessions.get(token)
            if session is not None and session[1]==owner:
                _sessions.pop(token,None)
                return session[0]
    return None

"""Request-local authenticated business context."""
from contextvars import ContextVar

_business = ContextVar('authenticated_business', default=None)

def set_business(value):
    _business.set(value)

def bind_session(token, account_id, owner):
    from services import auth_sessions
    if auth_sessions.validate(token, account_id, owner) != account_id:
        _business.set(None)
        raise PermissionError('Authentication required')
    _business.set((token,account_id,owner))

def business_id():
    value = _business.get()
    if not value:
        raise PermissionError('Authentication required')
    if isinstance(value,tuple):
        from services import auth_sessions
        token,account_id,owner=value
        if auth_sessions.validate(token,account_id,owner)!=account_id:
            _business.set(None)
            raise PermissionError('Authentication required')
        return account_id
    return value

def require_owner(value):
    if value != business_id():
        raise PermissionError('Business record not found')

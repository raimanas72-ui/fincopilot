import unittest
import threading
from concurrent.futures import ThreadPoolExecutor
from unittest.mock import patch
from services import auth_sessions
from services.business_context import bind_session, business_id, set_business


class SessionSecurityTests(unittest.TestCase):
    def setUp(self):
        with auth_sessions._lock:auth_sessions._sessions.clear()
    def tearDown(self):
        set_business(None)
        with auth_sessions._lock:auth_sessions._sessions.clear()

    def test_session_is_bound_to_server_connection_and_account(self):
        first=auth_sessions.issue('shop-a','connection-a');second=auth_sessions.issue('shop-b','connection-b')
        self.assertIsNone(auth_sessions.validate(first,'shop-b','connection-a'))
        self.assertIsNone(auth_sessions.validate(first,'shop-a','connection-b'))
        with self.assertRaises(PermissionError):bind_session(first,'shop-a','connection-b')
        bind_session(first,'shop-a','connection-a');self.assertEqual(business_id(),'shop-a')
        auth_sessions.revoke(first,'connection-b')
        self.assertEqual(auth_sessions.validate(first,'shop-a','connection-a'),'shop-a')
        self.assertEqual(auth_sessions.validate(second,'shop-b','connection-b'),'shop-b')

    def test_idle_expiry_and_logout_revoke_at_operation_time(self):
        with patch.object(auth_sessions.time,'monotonic',return_value=100.0):
            token=auth_sessions.issue('shop-a','connection-a')
            bind_session(token,'shop-a','connection-a');self.assertEqual(business_id(),'shop-a')
        with patch.object(auth_sessions.time,'monotonic',return_value=100.0+auth_sessions.IDLE_SECONDS):
            with self.assertRaises(PermissionError):business_id()
        with patch.object(auth_sessions.time,'monotonic',return_value=9000.0):
            token=auth_sessions.issue('shop-a','connection-a');bind_session(token,'shop-a','connection-a')
            auth_sessions.revoke(token,'connection-a')
            with self.assertRaises(PermissionError):business_id()

    def test_activity_extends_only_the_active_connection(self):
        with patch.object(auth_sessions.time,'monotonic',return_value=0):
            a=auth_sessions.issue('shop-a','a');b=auth_sessions.issue('shop-b','b')
        with patch.object(auth_sessions.time,'monotonic',return_value=1000):
            self.assertEqual(auth_sessions.validate(a,'shop-a','a',touch=True),'shop-a')
        with patch.object(auth_sessions.time,'monotonic',return_value=1801):
            self.assertEqual(auth_sessions.validate(a,'shop-a','a'),'shop-a')
            self.assertIsNone(auth_sessions.validate(b,'shop-b','b'))

    def test_simultaneous_contexts_do_not_cross_accounts(self):
        token_a=auth_sessions.issue('shop-a','connection-a');token_b=auth_sessions.issue('shop-b','connection-b')
        barrier=threading.Barrier(2)
        def run(token,account,owner):
            bind_session(token,account,owner);barrier.wait(timeout=5)
            return business_id()
        with ThreadPoolExecutor(max_workers=2) as pool:
            first=pool.submit(run,token_a,'shop-a','connection-a')
            second=pool.submit(run,token_b,'shop-b','connection-b')
            self.assertEqual(first.result(),'shop-a');self.assertEqual(second.result(),'shop-b')

if __name__=='__main__':unittest.main()

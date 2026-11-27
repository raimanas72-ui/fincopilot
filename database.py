"""SQLite persistence and fixed financial queries; no model-generated SQL."""
import json
import os
import sqlite3
from contextlib import contextmanager, closing
from datetime import date
from pathlib import Path

import pandas as pd

from utils.validation import validate_transaction

DB_PATH = Path(os.getenv("FINANCE_DB", Path(__file__).parent / "data" / "finance.db"))
from services.business_context import business_id


@contextmanager
def connection():
    DB_PATH.parent.mkdir(parents=True, exist_ok=True)
    conn = sqlite3.connect(DB_PATH)
    conn.execute("PRAGMA foreign_keys = ON")
    conn.row_factory = sqlite3.Row
    try:
        yield conn
        conn.commit()
    except Exception:
        conn.rollback()
        raise
    finally:
        conn.close()


def init_db():
    """Create the local demo schema if absent."""
    # Preserve any pre-existing SQLite database before legacy schema upgrades.
    if DB_PATH.exists():
        with closing(sqlite3.connect(DB_PATH)) as probe:
            names = {r[0] for r in probe.execute("SELECT name FROM sqlite_master WHERE type='table'")}
            columns = {r[1] for r in probe.execute('PRAGMA table_info(reconciliation_runs)')}
            needs_upgrade = not {'transactions','audit_log','voice_proposals','reconciliation_runs'}.issubset(names) or 'details_json' not in columns
            if needs_upgrade:
                from datetime import datetime
                backup = DB_PATH.with_name(DB_PATH.stem + '_before_legacy_upgrade_' + datetime.now().strftime('%Y%m%d_%H%M%S_%f') + '.db')
                destination = sqlite3.connect(backup)
                try:
                    probe.backup(destination)
                finally:
                    destination.close()
    with connection() as db:
        db.executescript("""
        CREATE TABLE IF NOT EXISTS transactions (
          id INTEGER PRIMARY KEY, business_id TEXT NOT NULL, date TEXT NOT NULL,
          type TEXT NOT NULL, party TEXT NOT NULL, item TEXT NOT NULL,
          quantity REAL NOT NULL, amount REAL NOT NULL, payment_mode TEXT NOT NULL,
          status TEXT NOT NULL, source TEXT NOT NULL,
          created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
          updated_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
        );
        CREATE TABLE IF NOT EXISTS audit_log (
          id INTEGER PRIMARY KEY, timestamp TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
          actor TEXT NOT NULL, action TEXT NOT NULL, input_summary TEXT,
          details TEXT, confirmation_status TEXT, outcome TEXT NOT NULL
        );
        CREATE TABLE IF NOT EXISTS voice_proposals (
          id INTEGER PRIMARY KEY, timestamp TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
          transcript TEXT NOT NULL, parsed_fields TEXT NOT NULL, confidence REAL NOT NULL,
          confirmation_status TEXT NOT NULL DEFAULT 'pending', saved_transaction_id INTEGER
        );
        CREATE TABLE IF NOT EXISTS reconciliation_runs (
          id INTEGER PRIMARY KEY, timestamp TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
          summary TEXT NOT NULL, details_json TEXT
        );
        """)
        # Older demo databases have only the summary column. Preserve their rows.
        columns = {row[1] for row in db.execute("PRAGMA table_info(reconciliation_runs)")}
        if "details_json" not in columns:
            db.execute("ALTER TABLE reconciliation_runs ADD COLUMN details_json TEXT")


def audit(action, summary="", details=None, confirmation="n/a", outcome="ok", actor="local-user"):
    with connection() as db:
        db.execute("INSERT INTO audit_log(business_id,actor,action,input_summary,details,confirmation_status,outcome) VALUES(?,?,?,?,?,?,?)",
                   (business_id(), actor, action, str(summary)[:300], json.dumps(details, default=str), confirmation, outcome))


def audits():
    with connection() as db:
        return pd.read_sql_query("SELECT timestamp,actor,action,input_summary,details,confirmation_status,outcome FROM audit_log WHERE business_id=? ORDER BY id DESC LIMIT 200", db, params=(business_id(),))


def insert_transaction(raw, source="manual"):
    record = validate_transaction(raw)
    with connection() as db:
        cur = db.execute("""INSERT INTO transactions
          (business_id,date,type,party,item,quantity,amount,payment_mode,status,source)
          VALUES(?,?,?,?,?,?,?,?,?,?)""",
          (business_id(), *(record[k] for k in ["date","type","party","item","quantity","amount","payment_mode","status"]), source))
        return cur.lastrowid


def update_transaction(tx_id, raw):
    record = validate_transaction(raw)
    with connection() as db:
        cur = db.execute("""UPDATE transactions SET date=?,type=?,party=?,item=?,quantity=?,
          amount=?,payment_mode=?,status=?,updated_at=CURRENT_TIMESTAMP
          WHERE business_id=? AND id=?""",
          (*(record[k] for k in ["date","type","party","item","quantity","amount","payment_mode","status"]), business_id(), int(tx_id)))
        if cur.rowcount != 1:
            raise ValueError("Transaction not found")


def delete_transaction(tx_id):
    with connection() as db:
        cur = db.execute("DELETE FROM transactions WHERE business_id=? AND id=?", (business_id(), int(tx_id)))
        if cur.rowcount != 1:
            raise ValueError("Transaction not found")


def ledger():
    with connection() as db:
        return pd.read_sql_query("SELECT * FROM transactions WHERE business_id=? ORDER BY date DESC,id DESC", db, params=(business_id(),))


def month_bounds(month):
    start = date.fromisoformat(month + "-01")
    end = date(start.year + (start.month == 12), start.month % 12 + 1, 1)
    return start.isoformat(), end.isoformat()


def scalar(sql, params=()):
    with connection() as db:
        return db.execute(sql, params).fetchone()[0] or 0


def dues():
    """Unpaid credit sales less recorded customer payments per party, floored at zero."""
    with connection() as db:
        rows = db.execute("""SELECT party,
          SUM(CASE WHEN type='sale' AND status='unpaid' THEN amount ELSE 0 END) AS credit,
          SUM(CASE WHEN type='customer_payment' THEN amount ELSE 0 END) AS received
          FROM transactions WHERE business_id=? GROUP BY party""", (business_id(),)).fetchall()
    return round(sum(max(0, r["credit"] - r["received"]) for r in rows), 2)


def dashboard(month):
    """Return KPIs and charts sourced exclusively from SQLite."""
    start, end = month_bounds(month)
    where = (business_id(), start, end)
    with connection() as db:
        sums = db.execute("""SELECT
          COALESCE(SUM(CASE WHEN type='sale' THEN amount END),0) sales,
          COALESCE(SUM(CASE WHEN type IN ('purchase','expense') THEN amount END),0) costs
          FROM transactions WHERE business_id=? AND date>=? AND date<?""", where).fetchone()
        daily = pd.read_sql_query("""SELECT date,SUM(amount) sales FROM transactions WHERE business_id=?
          AND date>=? AND date<? AND type='sale' GROUP BY date ORDER BY date""", db, params=where)
        customers = pd.read_sql_query("""SELECT party,SUM(amount) sales FROM transactions WHERE business_id=?
          AND date>=? AND date<? AND type='sale' GROUP BY party ORDER BY sales DESC LIMIT 5""", db, params=where)
        expenses = pd.read_sql_query("""SELECT item,SUM(amount) amount FROM transactions WHERE business_id=?
          AND date>=? AND date<? AND type='expense' GROUP BY item ORDER BY amount DESC LIMIT 5""", db, params=where)
        recent = pd.read_sql_query("""SELECT date,type,party,item,amount,payment_mode,status
          FROM transactions WHERE business_id=? ORDER BY date DESC,id DESC LIMIT 10""", db, params=(business_id(),))
    return dict(sales=round(sums["sales"],2), costs=round(sums["costs"],2),
                profit=round(sums["sales"]-sums["costs"],2), dues=dues(),
                daily=daily, customers=customers, expenses=expenses, recent=recent)


def question_result(intent, month):
    """Dispatch a closed list of intents to fixed parameterized queries."""
    start, end = month_bounds(month)
    if intent == "monthly_sales":
        return {"sales_inr": round(scalar("SELECT SUM(amount) FROM transactions WHERE business_id=? AND type='sale' AND date>=? AND date<?", (business_id(),start,end)),2), "month": month}
    if intent == "monthly_expenses":
        with connection() as db:
            rows = db.execute("""SELECT item,SUM(amount) amount FROM transactions WHERE business_id=?
              AND type='expense' AND date>=? AND date<? GROUP BY item ORDER BY amount DESC LIMIT 5""", (business_id(),start,end)).fetchall()
        return {"expenses_inr": round(scalar("SELECT SUM(amount) FROM transactions WHERE business_id=? AND type IN ('purchase','expense') AND date>=? AND date<?", (business_id(),start,end)),2), "top_expense_categories": [dict(r) for r in rows], "month":month}
    if intent == "outstanding_dues":
        return {"customer_dues_inr": dues()}
    if intent == "cash_flow_summary":
        with connection() as db:
            row = db.execute("""SELECT
              COALESCE(SUM(CASE WHEN (type='sale' AND status='paid') OR type='customer_payment' THEN amount END),0) inflows,
              COALESCE(SUM(CASE WHEN (type IN ('purchase','expense') AND status='paid') OR type='supplier_payment' THEN amount END),0) outflows
              FROM transactions WHERE business_id=? AND date>=? AND date<?""", (business_id(),start,end)).fetchone()
        return {"inflows_inr": round(row["inflows"],2), "outflows_inr":round(row["outflows"],2), "net_inr":round(row["inflows"]-row["outflows"],2), "month":month}
    if intent == "gstr2b_reconciliation_status":
        with connection() as db:
            row = db.execute("SELECT summary FROM reconciliation_runs WHERE business_id=? ORDER BY id DESC LIMIT 1", (business_id(),)).fetchone()
        return json.loads(row[0]) if row else {"message":"No reconciliation run yet"}
    return {"message":"Please ask about sales, expenses, customer dues, cash flow, or GSTR-2B unmatched invoices."}


def save_reconciliation(summary, details=None):
    with connection() as db:
        db.execute("INSERT INTO reconciliation_runs(business_id,summary,details_json) VALUES(?,?,?)",
                   (business_id(), json.dumps(summary), json.dumps(details or [], default=str)))


def latest_reconciliation():
    """Return the last manual comparison, including source-row exceptions when available."""
    with connection() as db:
        row = db.execute("SELECT id,timestamp,summary,details_json FROM reconciliation_runs WHERE business_id=? ORDER BY id DESC LIMIT 1", (business_id(),)).fetchone()
    if not row:
        return None
    return {"run_id":row["id"], "timestamp":row["timestamp"],
            "summary":json.loads(row["summary"]),
            "exceptions":json.loads(row["details_json"] or "[]")}

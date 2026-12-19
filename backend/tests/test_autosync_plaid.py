"""Misión 2026-12-17-autosync-plaid: KoreX pulls Plaid by itself at the 07:00 / 17:15 batches.

Fixtures only (FakeGateway): no network, no real Plaid. Every acceptance criterion of the
mission has a test here; the H-01 guards (no global token, no route without auth) are also
in tests/test_plaid_disabled.py.
EV-03: every write in the run is per user and per Item, and a second identical run writes nothing.
"""
import logging
import re
from datetime import date, datetime, timedelta, timezone
from decimal import Decimal as D
from pathlib import Path

import pytest
from cryptography.fernet import Fernet
from sqlmodel import Session, select

import autosync
import database
from auth import get_current_user_id
from main import app
from models import (Account, ApiTokenAudit, CutHistory, PlaidItem, PlaidSyncRun, RecurringSubscription,
                    SyncState, Transaction, UserSettings)
from plaid_gateway import PlaidError

U1 = "a1a1a1a1-0000-4000-a000-0000000000a1"
U2 = "b2b2b2b2-0000-4000-a000-0000000000b2"
TOKENS = {"item-1": "access-sandbox-SECRET-ONE", "item-2": "access-sandbox-SECRET-TWO",
          "item-3": "access-sandbox-SECRET-THREE"}
HOY = date(2026, 12, 17)
NOW = datetime(2026, 12, 17, 13, 5, tzinfo=timezone.utc)  # 07:05 in America/Chicago


# ── Fake Plaid ────────────────────────────────────────────────────────────

def _acc(aid, name, typ, subtype, available, current, mask="0000"):
    return {"account_id": aid, "name": name, "mask": mask, "type": typ, "subtype": subtype,
            "available": None if available is None else D(available), "current": None if current is None else D(current)}


def _tx(tid, aid, amount, day, name, merchant=None, pending=False, category=None):
    return {"transaction_id": tid, "account_id": aid, "amount": D(amount), "date": day, "name": name,
            "merchant_name": merchant, "category": category, "pending": pending}


def _liab(aid, issue, stmt, minimum, due):
    return {"account_id": aid, "last_statement_issue_date": issue, "last_statement_balance": D(stmt),
            "minimum_payment_amount": D(minimum), "next_payment_due_date": due}


class FakeGateway:
    """Per access token: accounts, liabilities and the /transactions/sync pages by cursor."""

    def __init__(self):
        self.data = {}
        self.fail = {}      # token -> list of error codes to raise, consumed one per call
        self.calls = []

    def set(self, token, accounts=(), liabilities=(), pages=None):
        self.data[token] = {"accounts": list(accounts), "liabilities": list(liabilities),
                            "pages": pages or {None: {"added": [], "modified": [], "removed": [], "next_cursor": "c0", "has_more": False}}}

    def _maybe_fail(self, token, what):
        self.calls.append((what, token))
        queue = self.fail.get(token)
        if queue:
            raise PlaidError(queue.pop(0))

    def accounts(self, token):
        self._maybe_fail(token, "accounts")
        return [dict(a) for a in self.data[token]["accounts"]]

    def liabilities(self, token):
        self._maybe_fail(token, "liabilities")
        if not self.data[token]["liabilities"]:
            raise PlaidError("NO_LIABILITY_ACCOUNTS")
        return [dict(x) for x in self.data[token]["liabilities"]]

    def transactions_sync(self, token, cursor):
        self._maybe_fail(token, "transactions_sync")
        pages = self.data[token]["pages"]
        return pages.get(cursor) or {"added": [], "modified": [], "removed": [], "next_cursor": cursor, "has_more": False}

    def create_link_token(self, user_id, access_token=None):
        self.calls.append(("link", user_id))
        return {"link_token": "link-sandbox-abc", "expiration": "2026-12-17T18:00:00Z"}

    def exchange_public_token(self, public_token):
        self.calls.append(("exchange", public_token))
        return {"access_token": TOKENS["item-3"], "item_id": "item-3"}

    def item_remove(self, token):
        self.calls.append(("remove", token))


# ── Fixtures ──────────────────────────────────────────────────────────────

@pytest.fixture
def env(monkeypatch):
    monkeypatch.setenv("AUTOSYNC_PLAID_ENABLED", "1")
    monkeypatch.setenv("PLAID_CLIENT_ID", "test-client")
    monkeypatch.setenv("PLAID_SECRET", "test-secret")
    monkeypatch.setenv("PLAID_TOKEN_KEY", Fernet.generate_key().decode())
    gw = FakeGateway()
    monkeypatch.setattr(autosync, "get_gateway", lambda: gw)
    monkeypatch.setattr(autosync, "_sleep", lambda s: None)  # backoff without waiting
    return gw


@pytest.fixture(autouse=True)
def clean():
    yield
    app.dependency_overrides.pop(get_current_user_id, None)
    with Session(database.engine) as s:
        for model in (Transaction, CutHistory, RecurringSubscription, PlaidItem, PlaidSyncRun, SyncState,
                      UserSettings, ApiTokenAudit, Account):
            for row in s.exec(select(model).where(model.user_id.in_([U1, U2]))).all():
                s.delete(row)
        s.commit()


@pytest.fixture
def as_user():
    def _set(uid):
        app.dependency_overrides[get_current_user_id] = lambda: uid
    return _set


def add(s, row):
    s.add(row)
    s.commit()
    s.refresh(row)
    return row


def make_item(user_id, item_id):
    with Session(database.engine) as s:
        return add(s, PlaidItem(user_id=user_id, item_id=item_id,
                                access_token_enc=autosync.encrypt_token(TOKENS[item_id]))).id


def korex_account(user_id, name, typ, plaid_id, balance="0", **kw):
    with Session(database.engine) as s:
        return add(s, Account(user_id=user_id, name=name, type=typ, balance=D(balance), plaid_account_id=plaid_id, **kw)).id


def snapshot(user_id):
    """Everything a run may write, as plain values: proves 'zero changes' row by row."""
    with Session(database.engine) as s:
        return {
            "accounts": sorted((a.id, str(a.balance)) for a in s.exec(select(Account).where(Account.user_id == user_id))),
            "txs": sorted((t.plaid_transaction_id, t.account_id, t.date, str(t.amount), t.description, t.category)
                          for t in s.exec(select(Transaction).where(Transaction.user_id == user_id))),
            "cuts": sorted((c.account_id, c.cut_date, str(c.reported_balance), str(c.statement_minimum),
                            c.statement_due_date, c.source) for c in s.exec(select(CutHistory).where(CutHistory.user_id == user_id))),
            "subs": sorted((x.id, x.next_charge_date, x.last_charge_date, x.alive_check_at, x.status)
                           for x in s.exec(select(RecurringSubscription).where(RecurringSubscription.user_id == user_id))),
        }


def bank_one(gw):
    """U1's bank: checking + Sapphire …0563 + Chase …4884 + Amex Gold, with statements."""
    gw.set(TOKENS["item-1"],
           accounts=[_acc("p-chk", "Checking", "depository", "checking", "1200.50", "1500.00"),
                     _acc("p-sap", "Sapphire", "credit", "credit card", None, "2100.00", "0563"),
                     _acc("p-frd", "Freedom", "credit", "credit card", None, "640.10", "4884"),
                     _acc("p-amx", "Amex Gold", "credit", "credit card", None, "2686.37", "1001")],
           liabilities=[_liab("p-sap", date(2026, 12, 10), "1980.00", "40.00", date(2027, 1, 6)),
                        _liab("p-frd", date(2026, 12, 5), "600.00", "35.00", date(2027, 1, 1)),
                        _liab("p-amx", date(2026, 12, 12), "2500.00", "80.00", date(2027, 1, 6))],
           pages={None: {"added": [_tx("t1", "p-chk", "15.49", "2026-12-09", "NETFLIX.COM", "Netflix"),
                                   _tx("t2", "p-chk", "-2600.00", "2026-12-15", "ACME PAYROLL DIRECT DEP"),
                                   _tx("t3", "p-sap", "-300.00", "2026-12-14", "PAYMENT THANK YOU"),
                                   _tx("t4", "p-chk", "9.99", "2026-12-16", "PENDING THING", pending=True)],
                         "modified": [], "removed": [], "next_cursor": "c1", "has_more": True},
                  "c1": {"added": [_tx("t5", "p-amx", "48.20", "2026-12-16", "WHOLE FOODS", "Whole Foods")],
                         "modified": [], "removed": [], "next_cursor": "c2", "has_more": False}})


def setup_u1(gw):
    ids = {"chk": korex_account(U1, "Checking", "checking", "p-chk", "999"),
           "sap": korex_account(U1, "Sapphire …0563", "debt", "p-sap", "1500", closing_day=10, due_day=6,
                                interest_rate=D("24.99"), min_payment=D("40")),
           "frd": korex_account(U1, "Chase …4884", "debt", "p-frd", "500", closing_day=5, due_day=1,
                                interest_rate=D("22.99"), min_payment=D("35")),
           "amx": korex_account(U1, "Amex Gold", "debt", "p-amx", "2000", closing_day=12, due_day=6,
                                interest_rate=D("28.74"), min_payment=D("80"))}
    bank_one(gw)
    ids["item"] = make_item(U1, "item-1")
    return ids


# ── Criterion 1: one batch updates balances/transactions/cuts; same batch twice = zero changes ──

def test_run_updates_everything_and_second_identical_run_changes_nothing(env):
    ids = setup_u1(env)
    before = snapshot(U1)
    run = autosync.run_user(U1, "07:00", HOY, now=NOW)
    after = snapshot(U1)
    assert after != before
    c = run["counts"]
    assert c["balances"] == 4 and c["tx_added"] == 4 and c["cuts"] == 3 and c["tx_removed"] == 0
    assert run["status"] == "ok" and run["errors"] == []
    # pending transactions are not stored (they come back as posted with another id)
    assert "t4" not in {t[0] for t in after["txs"]}
    # API calls are measured (cost is read, not estimated)
    assert c["api_calls"] == {"accounts_get": 1, "liabilities_get": 1, "transactions_sync": 2}
    print("\nCORRIDA 1 antes:", {k: len(v) for k, v in before.items()}, "después:", {k: len(v) for k, v in after.items()},
          "conteos:", c)

    # Same batch again (forced: the batch is already done) → nothing changes
    run2 = autosync.run_user(U1, "07:00", HOY, now=NOW, force=True)
    assert snapshot(U1) == after
    c2 = run2["counts"]
    assert (c2["balances"], c2["tx_added"], c2["tx_modified"], c2["tx_removed"], c2["cuts"],
            c2["subs_rolled"], c2["subs_flagged"]) == (0, 0, 0, 0, 0, 0, 0)
    print("CORRIDA 2 conteos:", c2)

    # A restart that lost the cursor (crash before the commit) replays the same pages: still nothing new
    with Session(database.engine) as s:
        item = s.get(PlaidItem, ids["item"])
        item.cursor = None
        add(s, item)
    run3 = autosync.run_user(U1, "07:00", HOY, now=NOW, force=True)
    assert snapshot(U1) == after and run3["counts"]["tx_added"] == 0


def test_payment_on_card_is_a_payment_and_spend_is_negative(env):
    ids = setup_u1(env)
    autosync.run_user(U1, "07:00", HOY, now=NOW)
    with Session(database.engine) as s:
        txs = {t.plaid_transaction_id: t for t in s.exec(select(Transaction).where(Transaction.user_id == U1))}
    assert txs["t3"].category == "payment" and txs["t3"].amount == D("300.00") and txs["t3"].account_id == ids["sap"]
    assert txs["t1"].amount == D("-15.49") and txs["t1"].description == "Netflix"
    assert txs["t2"].category == "income" and txs["t2"].amount == D("2600.00")


def test_modified_and_removed_transactions_are_applied_by_plaid_id(env):
    setup_u1(env)
    autosync.run_user(U1, "07:00", HOY, now=NOW)
    env.data[TOKENS["item-1"]]["pages"]["c2"] = {
        "added": [], "modified": [_tx("t5", "p-amx", "52.00", "2026-12-16", "WHOLE FOODS", "Whole Foods")],
        "removed": [{"transaction_id": "t1"}], "next_cursor": "c3", "has_more": False}
    run = autosync.run_user(U1, "17:15", HOY, now=NOW + timedelta(hours=11))
    assert (run["counts"]["tx_modified"], run["counts"]["tx_removed"]) == (1, 1)
    with Session(database.engine) as s:
        txs = {t.plaid_transaction_id: t for t in s.exec(select(Transaction).where(Transaction.user_id == U1))}
    assert "t1" not in txs and txs["t5"].amount == D("-52.00")


def test_operator_row_is_adopted_not_duplicated(env):
    """Doble conteo al arrancar: the operator already wrote the same payment without a Plaid id."""
    ids = setup_u1(env)
    with Session(database.engine) as s:
        add(s, Transaction(user_id=U1, account_id=ids["sap"], date="2026-12-14", amount=D("300.00"),
                           description="Pago Sapphire", category="payment"))
    autosync.run_user(U1, "07:00", HOY, now=NOW)
    with Session(database.engine) as s:
        rows = s.exec(select(Transaction).where(Transaction.user_id == U1, Transaction.account_id == ids["sap"])).all()
    assert len(rows) == 1 and rows[0].plaid_transaction_id == "t3"


# ── Criterion 2: checking = available, not current ──

def test_checking_balance_is_available_not_current(env):
    ids = setup_u1(env)
    autosync.run_user(U1, "07:00", HOY, now=NOW)
    with Session(database.engine) as s:
        chk = s.get(Account, ids["chk"])
        sap = s.get(Account, ids["sap"])
    assert chk.balance == D("1200.50")  # available, NOT current 1500.00
    assert sap.balance == D("2100.00")  # card: the debt (current)


# ── Criterion 3: liabilities → CutHistory, and the mission drops falta_estado ──

def _falta_estado(user_id):
    from helpers import build_daily_mission
    with Session(database.engine) as s:
        accounts = s.exec(select(Account).where(Account.user_id == user_id)).all()
        r = build_daily_mission(s, user_id, accounts, today=HOY)
    return {a["cuenta"] for a in r["avisos"] if a["tipo"] == "falta_estado"} | \
        {o["cuenta"] for o in r["obligaciones"] if o.get("aviso") == "falta_estado"}


def test_liabilities_fill_cut_history_and_falta_estado_disappears(env):
    ids = setup_u1(env)
    cards = {"Sapphire …0563", "Chase …4884", "Amex Gold"}
    assert cards <= _falta_estado(U1)  # before: the three cards have no real statement
    autosync.run_user(U1, "07:00", HOY, now=NOW)
    with Session(database.engine) as s:
        cuts = {c.account_id: c for c in s.exec(select(CutHistory).where(CutHistory.user_id == U1))}
    sap = cuts[ids["sap"]]
    assert (sap.cut_date, sap.reported_balance, sap.statement_minimum, sap.statement_due_date, sap.source) == \
        (date(2026, 12, 10), D("1980.00"), D("40.00"), date(2027, 1, 6), "automatica")
    assert cuts[ids["frd"]].statement_minimum == D("35.00") and cuts[ids["amx"]].statement_due_date == date(2027, 1, 6)
    assert not (cards & _falta_estado(U1))


# ── Criterion 4: subscriptions ──

def _sub(user_id, name, amount, nxt, freq="monthly", account_id=None):
    with Session(database.engine) as s:
        return add(s, RecurringSubscription(user_id=user_id, name=name, amount=D(amount), frequency=freq,
                                            next_charge_date=nxt, account_id=account_id)).id


def test_monthly_subscription_with_detected_charge_rolls_exactly_one_month(env):
    ids = setup_u1(env)
    sid = _sub(U1, "Netflix", "15.49", "2026-12-09", account_id=ids["chk"])
    run = autosync.run_user(U1, "07:00", HOY, now=NOW)
    with Session(database.engine) as s:
        sub = s.get(RecurringSubscription, sid)
    assert sub.next_charge_date == "2027-01-09" and sub.last_charge_date == "2026-12-09"
    assert sub.alive_check_at is None and run["counts"]["subs_rolled"] == 1


def test_overdue_subscription_without_charge_is_flagged_and_stays_active(env, client, as_user):
    setup_u1(env)
    sid = _sub(U1, "Gimnasio Fantasma", "30.00", "2026-11-20")  # 27 days late, no charge anywhere
    run = autosync.run_user(U1, "07:00", HOY, now=NOW)
    with Session(database.engine) as s:
        sub = s.get(RecurringSubscription, sid)
    assert sub is not None and sub.status == "active" and sub.next_charge_date == "2026-11-20"
    assert sub.alive_check_at == HOY.isoformat() and run["counts"]["subs_flagged"] == 1
    as_user(U1)
    [row] = [x for x in client.get("/api/subscriptions").json()["items"] if x["id"] == sid]
    assert row["sigue_viva"] is True and row["status"] == "active"


def test_subscription_not_yet_overdue_is_left_alone(env):
    setup_u1(env)
    sid = _sub(U1, "Spotify", "11.99", "2026-12-14")  # 3 days late: inside the monthly grace (7)
    autosync.run_user(U1, "07:00", HOY, now=NOW)
    with Session(database.engine) as s:
        sub = s.get(RecurringSubscription, sid)
    assert sub.next_charge_date == "2026-12-14" and sub.alive_check_at is None


# ── Criterion 5: a failing Item does not stop the others ──

def test_failing_item_does_not_block_other_items_or_users(env):
    ids = setup_u1(env)
    second = make_item(U1, "item-2")
    env.set(TOKENS["item-2"], accounts=[_acc("p-sav", "Savings", "depository", "savings", "50.00", "50.00")])
    env.fail[TOKENS["item-2"]] = ["INTERNAL_SERVER_ERROR", "INTERNAL_SERVER_ERROR", "INTERNAL_SERVER_ERROR",
                                  "INTERNAL_SERVER_ERROR"]
    u2_chk = korex_account(U2, "U2 Checking", "checking", "p-u2", "1")
    env.set(TOKENS["item-3"], accounts=[_acc("p-u2", "Checking", "depository", "checking", "777.00", "800.00")])
    make_item(U2, "item-3")

    stats = autosync.run_once(now=NOW)
    assert stats["users"] == 2
    with Session(database.engine) as s:
        assert s.get(Account, ids["chk"]).balance == D("1200.50")      # U1's healthy item synced
        assert s.get(Account, u2_chk).balance == D("777.00")           # the other user synced
        run = s.exec(select(PlaidSyncRun).where(PlaidSyncRun.user_id == U1)).one()
        bad = s.get(PlaidItem, second)
    assert run.status == "partial"
    assert run.errors == [{"item": second, "code": "INTERNAL_SERVER_ERROR", "attempts": 3}]
    assert bad.last_error == "INTERNAL_SERVER_ERROR"
    assert [c for c in env.calls if c == ("accounts", TOKENS["item-2"])] == [("accounts", TOKENS["item-2"])] * 3


def test_login_required_marks_item_and_is_not_retried(env):
    setup_u1(env)
    env.fail[TOKENS["item-1"]] = ["ITEM_LOGIN_REQUIRED", "ITEM_LOGIN_REQUIRED"]
    run = autosync.run_user(U1, "07:00", HOY, now=NOW)
    with Session(database.engine) as s:
        item = s.exec(select(PlaidItem).where(PlaidItem.user_id == U1)).one()
    assert item.status == "login_required" and run["status"] == "error"
    assert run["errors"][0]["attempts"] == 1
    # no sync was recorded: the status never invents a time
    with Session(database.engine) as s:
        assert s.exec(select(SyncState).where(SyncState.user_id == U1)).first() is None


def test_exception_inside_one_user_never_kills_the_run(env, monkeypatch):
    setup_u1(env)
    make_item(U2, "item-3")
    env.set(TOKENS["item-3"], accounts=[])
    real = autosync.run_user

    def boom(user_id, *a, **kw):
        if user_id == U1:
            raise RuntimeError("bug")
        return real(user_id, *a, **kw)
    monkeypatch.setattr(autosync, "run_user", boom)
    stats = autosync.run_once(now=NOW)
    assert stats["failed"] == 1 and stats["users"] == 2


# ── Criterion 7: /api/sync/status after an automatic run ──

def test_status_shows_automatica_and_the_real_run_time(env, client, as_user):
    setup_u1(env)
    before = datetime.utcnow().replace(microsecond=0)
    autosync.run_user(U1, "07:00", HOY, now=NOW)
    after = datetime.utcnow() + timedelta(seconds=1)
    as_user(U1)
    body = client.get("/api/sync/status").json()
    assert body["last_source"] == "automatica"
    when = datetime.fromisoformat(body["last_sync_at"]).replace(tzinfo=None)
    assert before <= when <= after


# ── Batches: windows, resume after restart, no double run ──

def test_due_window_by_user_timezone():
    chicago = "America/Chicago"
    assert autosync.due_window(datetime(2026, 12, 17, 12, 59, tzinfo=timezone.utc), chicago) == (date(2026, 12, 16), "17:15")
    assert autosync.due_window(datetime(2026, 12, 17, 13, 0, tzinfo=timezone.utc), chicago) == (date(2026, 12, 17), "07:00")
    assert autosync.due_window(datetime(2026, 12, 17, 23, 15, tzinfo=timezone.utc), chicago) == (date(2026, 12, 17), "17:15")
    assert autosync.due_window(datetime(2026, 12, 17, 7, 0, tzinfo=timezone.utc), "Europe/Madrid") == (date(2026, 12, 17), "07:00")


def test_batch_runs_once_and_resumes_a_stale_running_batch(env):
    setup_u1(env)
    with Session(database.engine) as s:
        add(s, UserSettings(user_id=U1, timezone="America/Chicago"))
        # a run that was interrupted by a restart 30 minutes ago
        add(s, PlaidSyncRun(user_id=U1, local_date=HOY, tanda="07:00", status="running",
                            started_at=datetime(2026, 12, 17, 12, 35)))
    stats = autosync.run_once(now=NOW)
    assert stats["ran"] == 1
    with Session(database.engine) as s:
        runs = s.exec(select(PlaidSyncRun).where(PlaidSyncRun.user_id == U1)).all()
    assert len(runs) == 1 and runs[0].status == "ok"
    assert autosync.run_once(now=NOW + timedelta(minutes=5))["ran"] == 0  # batch done: no second run


def test_fresh_running_batch_is_not_taken_over(env):
    setup_u1(env)
    with Session(database.engine) as s:
        add(s, PlaidSyncRun(user_id=U1, local_date=HOY, tanda="07:00", status="running",
                            started_at=NOW.replace(tzinfo=None) - timedelta(minutes=2)))
    assert autosync.run_once(now=NOW)["ran"] == 0


# ── Criterion 6: owner-only endpoints; the access token never leaks ──

NEW_ENDPOINTS = [
    ("get", "/api/autosync", None),
    ("post", "/api/autosync/link-token", {}),
    ("post", "/api/autosync/items", {"public_token": "public-sandbox-x"}),
    ("put", "/api/autosync/items/1/mapping", {"plaid_account_id": "p-chk", "account_id": 1}),
    ("delete", "/api/autosync/items/1", None),
    ("post", "/api/autosync/run", None),
    ("get", "/api/autosync/runs", None),
]


@pytest.mark.parametrize("method,path,body", NEW_ENDPOINTS)
def test_new_endpoints_require_auth(env, client, method, path, body):
    r = client.request(method.upper(), path, json=body)
    assert r.status_code == 401, (path, r.status_code)
    assert env.calls == []


def test_other_user_cannot_see_or_touch_my_items(env, client, as_user):
    ids = setup_u1(env)
    as_user(U2)
    assert client.get("/api/autosync").json()["items"] == []
    assert client.post("/api/autosync/link-token", json={"item_id": ids["item"]}).status_code == 404
    assert client.put(f"/api/autosync/items/{ids['item']}/mapping",
                      json={"plaid_account_id": "p-chk", "account_id": ids["chk"]}).status_code == 404
    assert client.delete(f"/api/autosync/items/{ids['item']}").status_code == 404
    with Session(database.engine) as s:
        assert s.get(PlaidItem, ids["item"]).status == "active"
    assert ("remove", TOKENS["item-1"]) not in env.calls


def test_mapping_only_to_own_account_and_to_the_items_account(env, client, as_user):
    ids = setup_u1(env)
    autosync.run_user(U1, "07:00", HOY, now=NOW)  # snapshot of the Item's accounts
    other = korex_account(U2, "U2 Checking", "checking", None)
    as_user(U1)
    url = f"/api/autosync/items/{ids['item']}/mapping"
    assert client.put(url, json={"plaid_account_id": "p-chk", "account_id": other}).status_code == 404
    assert client.put(url, json={"plaid_account_id": "p-nope", "account_id": ids["chk"]}).status_code == 404
    r = client.put(url, json={"plaid_account_id": "p-chk", "account_id": ids["chk"]})
    assert r.status_code == 200


def test_access_token_never_in_responses_logs_or_audit(env, client, as_user, caplog):
    caplog.set_level(logging.DEBUG)
    ids = setup_u1(env)
    env.set(TOKENS["item-3"], accounts=[_acc("p-new", "New", "depository", "checking", "5.00", "5.00")])
    env.fail[TOKENS["item-1"]] = ["INTERNAL_SERVER_ERROR"]
    as_user(U1)
    bodies = [
        client.post("/api/autosync/link-token", json={}).text,
        client.post("/api/autosync/link-token", json={"item_id": ids["item"]}).text,
        client.post("/api/autosync/items", json={"public_token": "public-sandbox-x", "institution_name": "Chase"}).text,
        client.post("/api/autosync/run").text,
        client.get("/api/autosync").text,
        client.get("/api/autosync/runs").text,
        client.get("/api/sync/status").text,
    ]
    item3 = client.get("/api/autosync").json()["items"]
    assert {i["institution_name"] for i in item3} >= {"Chase"}
    with Session(database.engine) as s:
        stored = [i.access_token_enc for i in s.exec(select(PlaidItem).where(PlaidItem.user_id == U1))]
        audit = [repr(a) for a in s.exec(select(ApiTokenAudit).where(ApiTokenAudit.user_id == U1))]
        runs = [repr(r) for r in s.exec(select(PlaidSyncRun).where(PlaidSyncRun.user_id == U1))]
    haystack = "\n".join(bodies + [r.getMessage() for r in caplog.records] + audit + runs + stored)
    for tok in TOKENS.values():
        assert tok not in haystack
    assert "access_token" not in "\n".join(bodies)
    assert all(t.startswith("gAAAA") for t in stored)  # Fernet ciphertext at rest
    assert sorted(autosync.decrypt_token(t) for t in stored) == sorted([TOKENS["item-1"], TOKENS["item-3"]])


def test_source_never_logs_the_access_token():
    """grep: no log line, print or HTTP detail in the auto-sync code interpolates a token."""
    root = Path(__file__).resolve().parents[1]
    offenders = []
    for f in ("autosync.py", "plaid_gateway.py", "routers/autosync.py"):
        for n, line in enumerate((root / f).read_text(encoding="utf-8").splitlines(), 1):
            if re.search(r"(logger\.\w+|logging\.\w+|print|detail\s*=|HTTPException)\(.*(access_token|token\b)", line):
                offenders.append(f"{f}:{n}: {line.strip()}")
    assert offenders == []


def test_delete_item_wipes_the_token(env, client, as_user):
    ids = setup_u1(env)
    as_user(U1)
    assert client.delete(f"/api/autosync/items/{ids['item']}").status_code == 200
    with Session(database.engine) as s:
        item = s.get(PlaidItem, ids["item"])
    assert item.status == "revoked" and item.access_token_enc == ""
    assert ("remove", TOKENS["item-1"]) in env.calls
    assert autosync.run_user(U1, "07:00", HOY, now=NOW)["counts"]["balances"] == 0  # nothing to sync


# ── Migration: one chain, RLS on the new tables, up and down on SQLite ──

def test_autosync_migration_single_head_rls_up_and_down():
    import importlib.util
    import sqlalchemy as sa
    from alembic.config import Config
    from alembic.migration import MigrationContext
    from alembic.operations import Operations
    from alembic.script import ScriptDirectory
    backend = Path(__file__).resolve().parents[1]
    script = ScriptDirectory.from_config(Config(str(backend / "alembic.ini")))
    assert len(script.get_heads()) == 1  # one chain; later migrations (b3e7a9d2c5f1, families) move the head on
    assert "d6f2a8c4e1b9" in {r.revision for r in script.walk_revisions()}
    path = next((backend / "alembic" / "versions").glob("d6f2a8c4e1b9_*.py"))
    spec = importlib.util.spec_from_file_location("mig_autosync", path)
    mig = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mig)
    assert mig.down_revision == "a2d5f8c3b917"
    text = path.read_text(encoding="utf-8")
    assert "plaid_items ENABLE ROW LEVEL SECURITY" in text and "plaid_sync_runs ENABLE ROW LEVEL SECURITY" in text
    assert "CREATE POLICY" not in text
    engine = sa.create_engine("sqlite://")
    with engine.begin() as conn:
        conn.execute(sa.text("CREATE TABLE recurring_subscriptions (id INTEGER PRIMARY KEY, name VARCHAR)"))
        with Operations.context(MigrationContext.configure(conn)):
            mig.upgrade()
        assert {"plaid_items", "plaid_sync_runs"} <= set(sa.inspect(conn).get_table_names())
        cols = {c["name"] for c in sa.inspect(conn).get_columns("recurring_subscriptions")}
        assert {"last_charge_date", "alive_check_at"} <= cols
        model_cols = set(PlaidItem.__table__.columns.keys())
        assert {c["name"] for c in sa.inspect(conn).get_columns("plaid_items")} == model_cols
        assert {c["name"] for c in sa.inspect(conn).get_columns("plaid_sync_runs")} == set(PlaidSyncRun.__table__.columns.keys())
    with engine.begin() as conn:
        with Operations.context(MigrationContext.configure(conn)):
            mig.downgrade()
        assert set(sa.inspect(conn).get_table_names()) == {"recurring_subscriptions"}


# ── The real gateway maps Plaid's shapes (no network: a stand-in for plaid_api) ──

def test_gateway_maps_plaid_responses_and_hides_errors(monkeypatch):
    import plaid_gateway

    class R:
        def __init__(self, d):
            self.d = d

        def to_dict(self):
            return self.d

    class Api:
        def accounts_get(self, req):
            return R({"accounts": [{"account_id": "a1", "name": "Chk", "official_name": None, "mask": "1",
                                    "type": "depository", "subtype": "checking",
                                    "balances": {"available": 10.5, "current": 12.0}}]})

        def liabilities_get(self, req):
            return R({"liabilities": {"credit": [{"account_id": "c1", "last_statement_issue_date": date(2026, 12, 10),
                                                  "last_statement_balance": 1980.0, "minimum_payment_amount": 40.0,
                                                  "next_payment_due_date": "2027-01-06"}]}})

        def transactions_sync(self, req):
            return R({"added": [{"transaction_id": "t", "account_id": "a1", "amount": 15.49, "date": date(2026, 12, 9),
                                 "name": "NETFLIX", "merchant_name": "Netflix", "pending": False,
                                 "category": None, "personal_finance_category": {"primary": "ENTERTAINMENT"}}],
                      "modified": [], "removed": [{"transaction_id": "old"}], "next_cursor": "n", "has_more": False})

        def item_remove(self, req):
            class E(Exception):
                body = '{"error_code": "ITEM_NOT_FOUND", "error_message": "access-sandbox-LEAK"}'
            raise E("HTTP body with access-sandbox-LEAK")

    gw = plaid_gateway.PlaidGateway.__new__(plaid_gateway.PlaidGateway)
    gw._api = Api()
    [a] = gw.accounts("access-sandbox-x")
    assert (a["available"], a["current"], a["type"]) == (D("10.5"), D("12.0"), "depository")
    [c] = gw.liabilities("access-sandbox-x")
    assert (c["last_statement_balance"], c["next_payment_due_date"]) == (D("1980.0"), date(2027, 1, 6))
    page = gw.transactions_sync("access-sandbox-x", None)
    assert page["added"][0]["date"] == "2026-12-09" and page["added"][0]["category"] == "ENTERTAINMENT"
    assert page["removed"] == [{"transaction_id": "old"}] and page["next_cursor"] == "n"
    with pytest.raises(plaid_gateway.PlaidError) as err:
        gw.item_remove("access-sandbox-x")
    assert err.value.code == "ITEM_NOT_FOUND" and "LEAK" not in str(err.value)
    assert err.value.__cause__ is None and err.value.__suppress_context__

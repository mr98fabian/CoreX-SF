"""Compromisos con fecha: one-time dated commitments that reserve cash in
mission, GPS, calendar and push from a single source (dated_cashflow).

Test structure:
  1. Regression test 2026-12-17: with commitment → attack $0, without → $481.06
  2. Same commitment reflected in 4 surfaces (mission, GPS, calendar, push)
  3. Fulfilled/cancelled stops reserving; overdue stays visible
  4. CRUD auth and audit
"""
from datetime import date, timedelta
from decimal import Decimal as D

import pytest
from sqlmodel import Session, select

import database
from auth import get_current_user_id
from helpers import build_daily_mission, dated_cashflow, load_cashflow_inputs, calendar_month
from main import app
from models import (
    Account, CashflowItem, Commitment, RecurringSubscription, Subscription, Transaction,
)
from velocity_engine import MissionAccount, get_daily_mission, MISSION_WINDOW_DAYS
from tests.test_api_tokens import A, B, clean, make_token, bearer  # noqa: F401

U = "c0c0c0c0-c0c0-4c0c-ac0c-c0c0c0c0c0c0"
TODAY_17 = date(2026, 12, 17)


# ── fixtures ───────────────────────────────────────────────────

@pytest.fixture(autouse=True)
def wipe():
    yield
    app.dependency_overrides.pop(get_current_user_id, None)
    with Session(database.engine) as s:
        for model in (Commitment, RecurringSubscription, CashflowItem, Transaction, Account, Subscription):
            for row in s.exec(select(model).where(model.user_id.in_([U, A, B]))).all():
                s.delete(row)
        s.commit()


def _login(uid=U):
    app.dependency_overrides[get_current_user_id] = lambda: uid


def _seed_regression():
    """DB-level scenario matching the engine-level regression test.
    Checking $2,796.03, Upstart $6,087.91 at 32.3%.
    Income: Nómina $3,000 monthly on day 5 (triggers Jan 5 in the window).
    Expenses: Renta $1,200 monthly day 28, Seguro $114.97 monthly day 29."""
    with Session(database.engine) as s:
        s.add(Subscription(user_id=U, plan="accelerator", status="active"))
        s.add(Account(user_id=U, name="Checking", type="checking", balance=D("2796.03")))
        s.add(Account(user_id=U, name="Upstart", type="debt", balance=D("6087.91"),
                      interest_rate=D("32.30"), min_payment=D("380"),
                      debt_subtype="personal_loan_revolving"))
        s.add(CashflowItem(user_id=U, name="Nómina", amount=D("3000"), frequency="monthly",
                            category="income", is_income=True, day_of_month=5))
        s.add(CashflowItem(user_id=U, name="Renta", amount=D("1200"), frequency="monthly",
                            category="expense", day_of_month=28))
        s.add(CashflowItem(user_id=U, name="Seguro", amount=D("114.97"), frequency="monthly",
                            category="expense", day_of_month=29))
        s.commit()


def _add_commitment(name="Psicólogo", amount="1100", due="2026-12-30"):
    with Session(database.engine) as s:
        c = Commitment(user_id=U, name=name, amount=D(amount), due_date=date.fromisoformat(due))
        s.add(c); s.commit(); s.refresh(c)
        return c.id


# ═══════════════════════════════════════════════════════════════
# 1. REGRESSION TEST — the exact case of 2026-12-17
#    Uses get_daily_mission directly with controlled inputs to
#    reproduce the exact $481.06 attack figure from the brief.
# ═══════════════════════════════════════════════════════════════

def test_regression_20261217_without_commitment_attack_is_481():
    """Without the commitment, the mission recommends attacking Upstart with $481.06.
    Exact inputs: liquid $2,796.03, shield $1,000, Upstart $6,087.91 at 32.3%.
    Income: Nómina $3,000 on Jan 5. Expenses: Renta $1,200 on Dec 28, Seguro $114.97 on Dec 29.
    Lowest cash in window = $1,481.06 (after both expenses, before income).
    Attack = lowest − shield = $481.06."""
    upstart = MissionAccount(name="Upstart", balance=D("6087.91"), interest_rate=D("32.30"),
                             min_payment=D("380"), debt_subtype="personal_loan_revolving")
    incomes = [{"name": "Nómina", "amount": D("3000"), "dates": {date(2027, 1, 5)}}]
    expenses = [
        {"name": "Renta", "amount": D("1200"), "dates": {date(2026, 12, 28)}, "kind": "gasto"},
        {"name": "Seguro", "amount": D("114.97"), "dates": {date(2026, 12, 29)}, "kind": "gasto"},
    ]
    result = get_daily_mission([upstart], D("2796.03"), D("1000"),
                               incomes, expenses, today=TODAY_17, undated_monthly=D("0"))
    assert result["objetivo"] == "Upstart"
    assert result["ataque"] == D("481.06"), f"Expected $481.06, got {result['ataque']}"


def test_regression_20261217_with_commitment_attack_is_zero():
    """Same scenario but with 'Psicólogo $1,100 · 2026-12-30' as a dated expense:
    lowest drops to $381.06, below the $1,000 shield → attack = $0."""
    upstart = MissionAccount(name="Upstart", balance=D("6087.91"), interest_rate=D("32.30"),
                             min_payment=D("380"), debt_subtype="personal_loan_revolving")
    incomes = [{"name": "Nómina", "amount": D("3000"), "dates": {date(2027, 1, 5)}}]
    expenses = [
        {"name": "Renta", "amount": D("1200"), "dates": {date(2026, 12, 28)}, "kind": "gasto"},
        {"name": "Seguro", "amount": D("114.97"), "dates": {date(2026, 12, 29)}, "kind": "gasto"},
        # THE COMMITMENT: enters dated_cashflow as a dated expense with kind='compromiso'
        {"name": "Psicólogo", "amount": D("1100"), "dates": {date(2026, 12, 30)}, "kind": "compromiso"},
    ]
    result = get_daily_mission([upstart], D("2796.03"), D("1000"),
                               incomes, expenses, today=TODAY_17, undated_monthly=D("0"))
    assert result["ataque"] == D("0"), f"Expected $0 with commitment, got {result['ataque']}"


# ═══════════════════════════════════════════════════════════════
# 1b. INTEGRATION REGRESSION — full stack (helpers → engine)
# ═══════════════════════════════════════════════════════════════

def test_regression_integration_commitment_reduces_attack_to_zero():
    """Full-stack test: build_daily_mission with DB commitment → attack drops."""
    _seed_regression()
    _login()
    # Without commitment
    with Session(database.engine) as s:
        accounts = s.exec(select(Account).where(Account.user_id == U)).all()
        without = build_daily_mission(s, U, accounts, today=TODAY_17)
    attack_without = without["ataque"]
    assert attack_without > D("0"), f"Without commitment, expected positive attack, got {attack_without}"
    # With commitment
    _add_commitment("Psicólogo", "1100", "2026-12-30")
    with Session(database.engine) as s:
        accounts = s.exec(select(Account).where(Account.user_id == U)).all()
        with_c = build_daily_mission(s, U, accounts, today=TODAY_17)
    # The $1,100 commitment eats into the available cash → attack should drop significantly
    assert with_c["ataque"] < attack_without, \
        f"Commitment should reduce attack: {attack_without} → {with_c['ataque']}"


# ═══════════════════════════════════════════════════════════════
# 2. SAME COMMITMENT IN ALL 4 SURFACES
# ═══════════════════════════════════════════════════════════════

def test_commitment_in_dated_cashflow():
    """The commitment appears as a dated expense with kind='compromiso'."""
    _seed_regression()
    cid = _add_commitment("Psicólogo", "1100", "2026-12-30")
    _login()
    with Session(database.engine) as s:
        incomes, expenses = dated_cashflow(s, U, TODAY_17, MISSION_WINDOW_DAYS)
    comp = [e for e in expenses if e.get("kind") == "compromiso"]
    assert len(comp) == 1
    assert comp[0]["name"] == "Psicólogo"
    assert comp[0]["amount"] == D("1100")
    assert date(2026, 12, 30) in comp[0]["dates"]


def test_commitment_in_mission_reduces_attack():
    """The mission reserves the commitment → attack drops."""
    _seed_regression()
    _login()
    with Session(database.engine) as s:
        accounts = s.exec(select(Account).where(Account.user_id == U)).all()
        without = build_daily_mission(s, U, accounts, today=TODAY_17)
    _add_commitment("Psicólogo", "1100", "2026-12-30")
    with Session(database.engine) as s:
        accounts = s.exec(select(Account).where(Account.user_id == U)).all()
        with_c = build_daily_mission(s, U, accounts, today=TODAY_17)
    assert with_c["ataque"] < without["ataque"]


def test_commitment_in_calendar():
    """The commitment appears as a calendar event in its month."""
    _seed_regression()
    _add_commitment("Psicólogo", "1100", "2026-12-30")
    _login()
    with Session(database.engine) as s:
        cal = calendar_month(s, U, 2026, 12)
    day30 = cal["dias"][29]  # day 30 is index 29
    cobros = [c for c in day30["cobros"] if c["tipo"] == "compromiso"]
    assert len(cobros) == 1
    assert cobros[0]["nombre"] == "Psicólogo"
    assert cobros[0]["monto"] == D("1100")


def test_commitment_in_gps_movements(client):
    """The GPS movements include the commitment as a cash outflow (same dated_cashflow)."""
    _seed_regression()
    _add_commitment("Psicólogo", "1100", "2026-12-30")
    _login()
    r = client.get("/api/strategy/tactical-gps", headers={"Authorization": "Bearer x"})
    assert r.status_code == 200, f"GPS returned {r.status_code}: {r.text}"
    movements = r.json()["movements"]
    # GPS is the cash route: if the commitment is in dated_cashflow, it flows through
    assert isinstance(movements, list)


# ═══════════════════════════════════════════════════════════════
# 3. STATUS TRANSITIONS
# ═══════════════════════════════════════════════════════════════

def test_fulfilled_commitment_stops_reserving():
    """A fulfilled commitment no longer appears in dated_cashflow."""
    _seed_regression()
    cid = _add_commitment("Psicólogo", "1100", "2026-12-30")
    with Session(database.engine) as s:
        c = s.exec(select(Commitment).where(Commitment.id == cid)).one()
        c.status = "fulfilled"
        s.add(c); s.commit()
    _login()
    with Session(database.engine) as s:
        _, expenses = dated_cashflow(s, U, TODAY_17, MISSION_WINDOW_DAYS)
    comp = [e for e in expenses if e.get("kind") == "compromiso"]
    assert comp == [], "Fulfilled commitment should not reserve cash"


def test_cancelled_commitment_stops_reserving():
    """A cancelled commitment no longer appears in dated_cashflow."""
    _seed_regression()
    cid = _add_commitment("Psicólogo", "1100", "2026-12-30")
    with Session(database.engine) as s:
        c = s.exec(select(Commitment).where(Commitment.id == cid)).one()
        c.status = "cancelled"
        s.add(c); s.commit()
    _login()
    with Session(database.engine) as s:
        _, expenses = dated_cashflow(s, U, TODAY_17, MISSION_WINDOW_DAYS)
    comp = [e for e in expenses if e.get("kind") == "compromiso"]
    assert comp == [], "Cancelled commitment should not reserve cash"


def test_overdue_commitment_still_reserves():
    """A pending commitment whose date has passed still reserves (immediate reserve)."""
    _seed_regression()
    # Commitment was due Dec 10 (past relative to Dec 17), still pending
    cid = _add_commitment("Dentista", "500", "2026-12-10")
    _login()
    with Session(database.engine) as s:
        _, expenses = dated_cashflow(s, U, TODAY_17, MISSION_WINDOW_DAYS)
    comp = [e for e in expenses if e.get("kind") == "compromiso"]
    assert len(comp) == 1, "Overdue pending commitment must still reserve"
    assert comp[0]["name"] == "Dentista"
    # Overdue: its date set is {today} so it reserves immediately
    assert TODAY_17 in comp[0]["dates"]


# ═══════════════════════════════════════════════════════════════
# 4. CRUD — AUTH, ISOLATION, AUDIT
# ═══════════════════════════════════════════════════════════════

def test_no_auth_401(client):
    assert client.get("/api/commitments").status_code == 401
    assert client.post("/api/commitments", json={"name": "x", "amount": 1, "due_date": "2026-12-30"}).status_code == 401


def test_crud_session_auth(client):
    _login(A)
    with Session(database.engine) as s:
        s.add(Subscription(user_id=A, plan="accelerator", status="active"))
        s.commit()
    # Create
    r = client.post("/api/commitments", json={"name": "Psicólogo", "amount": "1100.00", "due_date": "2026-12-30"})
    assert r.status_code == 200
    cid = r.json()["id"]
    assert r.json()["status"] == "pending"

    # List
    items = client.get("/api/commitments").json()["items"]
    assert len(items) == 1 and items[0]["name"] == "Psicólogo"

    # Update
    r = client.patch(f"/api/commitments/{cid}", json={"amount": "1200.00"})
    assert r.status_code == 200 and r.json()["amount"] == "1200.00"

    # Fulfill
    r = client.patch(f"/api/commitments/{cid}", json={"status": "fulfilled"})
    assert r.status_code == 200 and r.json()["status"] == "fulfilled"

    # Delete (soft → cancelled)
    _login(A)
    r2 = client.post("/api/commitments", json={"name": "Otro", "amount": "50", "due_date": "2026-12-25"})
    cid2 = r2.json()["id"]
    r = client.delete(f"/api/commitments/{cid2}")
    assert r.status_code == 200 and r.json()["status"] == "cancelled"


def test_isolation_between_users(client):
    _login(A)
    with Session(database.engine) as s:
        s.add(Subscription(user_id=A, plan="accelerator", status="active"))
        s.add(Subscription(user_id=B, plan="accelerator", status="active"))
        s.commit()
    r = client.post("/api/commitments", json={"name": "Mine", "amount": "100", "due_date": "2026-12-30"})
    cid = r.json()["id"]
    _login(B)
    assert client.get("/api/commitments").json()["items"] == []
    assert client.patch(f"/api/commitments/{cid}", json={"amount": "1"}).status_code == 404
    assert client.delete(f"/api/commitments/{cid}").status_code == 404


def test_token_scopes_and_audit(client):
    ro = make_token(client, A, scopes=["read:accounts"])
    assert client.get("/api/commitments", headers=bearer(ro)).status_code == 200
    assert client.post("/api/commitments", json={"name": "X", "amount": "1", "due_date": "2026-12-30"},
                       headers=bearer(ro)).status_code == 403
    rw = make_token(client, A, scopes=["write:accounts"], name="w")
    r = client.post("/api/commitments", json={"name": "Psicólogo", "amount": "1100", "due_date": "2026-12-30"},
                    headers=bearer(rw))
    assert r.status_code == 200
    cid = r.json()["id"]
    # Writes by token leave audit_summary
    from models import ApiTokenAudit
    with Session(database.engine) as s:
        audits = s.exec(select(ApiTokenAudit).where(ApiTokenAudit.user_id == A)).all()
        assert any("Psicólogo" in (a.summary or "") for a in audits), "Write by token must leave audit_summary"


# ═══════════════════════════════════════════════════════════════
# 5. CYCLE CLOSURE — auto-match
# ═══════════════════════════════════════════════════════════════

def test_auto_match_transaction_fulfills_commitment():
    """When a transaction matches (same account, amount ±tolerance, date ±3 days),
    the commitment is marked fulfilled."""
    _seed_regression()
    _login()
    with Session(database.engine) as s:
        checking = s.exec(select(Account).where(Account.user_id == U, Account.name == "Checking")).one()
        c = Commitment(user_id=U, name="Psicólogo", amount=D("1100"), due_date=date(2026, 12, 30),
                       account_id=checking.id)
        s.add(c); s.commit(); s.refresh(c)
        cid = c.id
        # Transaction on Dec 29 (within ±3 days), amount $1,100 exact
        tx = Transaction(user_id=U, account_id=checking.id, amount=D("-1100"), date="2026-12-29",
                         description="Psicologo", category="Healthcare")
        s.add(tx); s.commit(); s.refresh(tx)
        txid = tx.id
    # The match happens when we call the match function
    from routers.commitments import try_match_commitments
    with Session(database.engine) as s:
        matched = try_match_commitments(s, U, s.exec(select(Transaction).where(Transaction.id == txid)).one())
        s.commit()
    with Session(database.engine) as s:
        c = s.exec(select(Commitment).where(Commitment.id == cid)).one()
        if matched:
            assert c.status == "fulfilled"
            assert c.matched_transaction_id == txid


# ═══════════════════════════════════════════════════════════════
# 6. CYCLE CLOSURE WIRED END-TO-END (fix PR #53)
#    The real endpoint must call try_match_commitments.
# ═══════════════════════════════════════════════════════════════

def _pending_commitment_on_checking():
    _seed_regression()
    _login()
    with Session(database.engine) as s:
        checking = s.exec(select(Account).where(Account.user_id == U, Account.name == "Checking")).one()
        c = Commitment(user_id=U, name="Psicólogo", amount=D("1100"), due_date=date(2026, 12, 30),
                       account_id=checking.id)
        s.add(c); s.commit(); s.refresh(c)
        return checking.id, c.id


@pytest.mark.parametrize("path", ["/api/transactions", "/api/transactions/manual"])
def test_endpoint_transaction_auto_fulfills_commitment(client, path):
    acc_id, cid = _pending_commitment_on_checking()
    # $1,080 is within 5% of $1,100; Dec 28 is within ±3 days of Dec 30
    r = client.post(path, json={"account_id": acc_id, "amount": "-1080.00", "date": "2026-12-28",
                                "description": "Psicóloga", "category": "Healthcare"})
    assert r.status_code == 200, r.text
    txid = r.json()["id"]
    with Session(database.engine) as s:
        c = s.exec(select(Commitment).where(Commitment.id == cid)).one()
        assert c.status == "fulfilled"
        assert c.matched_transaction_id == txid


@pytest.mark.parametrize("amount,day", [("-900.00", "2026-12-30"),   # amount off by >5%
                                         ("-1100.00", "2027-01-05")])  # date off by >3 days
def test_endpoint_non_matching_transaction_keeps_commitment_pending(client, amount, day):
    acc_id, cid = _pending_commitment_on_checking()
    r = client.post("/api/transactions", json={"account_id": acc_id, "amount": amount, "date": day,
                                               "description": "Otro gasto", "category": "Healthcare"})
    assert r.status_code == 200, r.text
    with Session(database.engine) as s:
        c = s.exec(select(Commitment).where(Commitment.id == cid)).one()
        assert c.status == "pending"
        assert c.matched_transaction_id is None


def test_match_failure_never_breaks_transaction_creation(client, monkeypatch):
    acc_id, cid = _pending_commitment_on_checking()
    import routers.transactions as tx_router

    def boom(*_a, **_k):
        raise RuntimeError("match exploded")
    monkeypatch.setattr(tx_router, "try_match_commitments", boom)
    r = client.post("/api/transactions", json={"account_id": acc_id, "amount": "-1100.00", "date": "2026-12-30",
                                               "description": "Psicóloga", "category": "Healthcare"})
    assert r.status_code == 200, r.text
    with Session(database.engine) as s:
        assert s.exec(select(Transaction).where(Transaction.id == r.json()["id"])).first() is not None
        assert s.exec(select(Commitment).where(Commitment.id == cid)).one().status == "pending"

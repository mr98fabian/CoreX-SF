"""Bug statement ≠ total V3 (2026-12-16): the daily mission reserved the TOTAL balance of a
card when the real statement was unknown, under labels like "estado", "corte por interés",
or "proyectado". Only a KNOWN statement (CutHistory of the current cycle) may set the
obligation; otherwise only the minimum + aviso.

Root cause: mission_obligations fell back to a.balance whenever no current-cycle CutHistory
existed — no history, stale-paid, stale-$0, or stale-unpaid. That made the engine reserve
thousands when only tens were actually due, starving the avalanche.

Fix: statement unknown → reserve only the card's minimum on its due date, with an "aviso"
flag ("falta_estado") so the UI/AI tells the user to sync the real statement. Known
statement → net of payments, as before. Overdue minimum → immediate obligation.

Regression matrix (all with fictitious amounts):
  (1)  total 3000 / statement 250 → reserves 250                 (known, net)
  (2)  total 3000 / statement 250 paid 100 → reserves 150        (known, net of payments)
  (3)  total 70 / statement 0    → reserves 0                    (known, $0)
  (4)  no history (manual card)  → minimum only + aviso           (unknown)
  (5)  stale cut, fully paid     → minimum only + aviso           (unknown)
  (6)  stale cut $0, saldo 70    → minimum only + aviso, NOT 70  (unknown)
  (7)  stale cut, unpaid         → minimum only + aviso, NOT total under any label
  (8)  overdue minimum + unknown → immediate obligation           (vencido)
  (9)  full mission: unknown doesn't block avalanche to EXACT target
  (10) sync: record cut → mission uses it; re-sync same cycle = no duplicate
"""
from datetime import date, timedelta
from decimal import Decimal as D

import pytest

from velocity_engine import MissionAccount, get_daily_mission, mission_obligations

HOY = date(2026, 12, 14)
INCOME = [{"name": "Nómina", "amount": D("2600"), "dates": {HOY + timedelta(days=i) for i in range(60) if (HOY + timedelta(days=i)).day in (1, 15)}}]


def card(name="TestCard", bal="1000", rate="24.99", mn="35", closing=12, due=6, **kw):
    return MissionAccount(name=name, balance=D(bal), interest_rate=D(rate), min_payment=D(mn),
                          debt_subtype="credit_card", closing_day=closing, due_day=due, **kw)


# ── (1) Statement known: reserves statement, never total ──────────────

def test_known_statement_reserves_statement_not_total():
    """total=3000, current-cycle CutHistory reported_balance=250 → reserves 250."""
    acc = card(bal="3000", closing=12, due=6,
               last_cut_date=date(2026, 12, 12), last_cut_reported=D("250"))
    obs = mission_obligations([acc], HOY)
    [o] = [o for o in obs if o["cuenta"] == "TestCard"]
    assert o["tipo"] == "estado"
    assert o["monto"] == D("250")
    assert "aviso" not in o  # known: no warning


# ── (2) Statement known, net of payments ──────────────────────────────

def test_known_statement_net_of_payments():
    """total=3000, statement=250, paid $100 since cut → reserves 150."""
    acc = card(bal="3000", closing=12, due=6,
               last_cut_date=date(2026, 12, 12), last_cut_reported=D("250"),
               paid_since_cut=D("100"))
    obs = mission_obligations([acc], HOY)
    [o] = [o for o in obs if o["cuenta"] == "TestCard"]
    assert o["monto"] == D("150")


# ── (3) Statement $0: no obligation for that due date ─────────────────

def test_zero_statement_no_obligation():
    """total=70, current-cycle CutHistory reported_balance=0 → reserves 0."""
    acc = card(bal="70", closing=12, due=6,
               last_cut_date=date(2026, 12, 12), last_cut_reported=D("0"))
    obs = [o for o in mission_obligations([acc], HOY) if o["cuenta"] == "TestCard" and o["tipo"] == "estado"]
    assert obs == []


# ── (4) No history (manual card): minimum only + aviso ────────────────

def test_manual_card_no_cut_history_reserves_minimum_only():
    """Manual card, no CutHistory: reserves minimum, NOT balance. Has aviso."""
    acc = card(bal="1500", closing=12, due=6)
    obs = mission_obligations([acc], HOY)
    card_obs = [o for o in obs if o["cuenta"] == "TestCard"]
    assert len(card_obs) == 1
    o = card_obs[0]
    assert o["tipo"] == "minimo"
    assert o["monto"] == D("35")  # min_payment, NOT 1500
    assert o.get("aviso") == "falta_estado"


# ── (5) Stale cut, fully paid: minimum only + aviso ───────────────────

def test_stale_cut_fully_paid_reserves_minimum():
    """Previous statement fully paid: reserves minimum, NOT balance."""
    acc = card(bal="2686.37", closing=12, due=6,
               last_cut_date=date(2026, 11, 12), last_cut_reported=D("0"),
               paid_since_cut=D("0"))
    obs = mission_obligations([acc], HOY)
    card_obs = [o for o in obs if o["cuenta"] == "TestCard"]
    assert len(card_obs) == 1
    o = card_obs[0]
    assert o["tipo"] == "minimo"
    assert o["monto"] <= D("100")  # a minimum, NOT 2686.37
    assert o.get("aviso") == "falta_estado"


# ── (6) Stale cut $0, saldo 70: NOT 70 ───────────────────────────────

def test_stale_cut_zero_with_balance_does_not_reserve_balance():
    """Stale cut $0, balance 70: reserves minimum (35), NOT 70."""
    acc = card(bal="70", closing=12, due=6,
               last_cut_date=date(2026, 11, 12), last_cut_reported=D("0"),
               paid_since_cut=D("0"))
    obs = mission_obligations([acc], HOY)
    card_obs = [o for o in obs if o["cuenta"] == "TestCard"]
    assert len(card_obs) == 1
    o = card_obs[0]
    assert o["tipo"] == "minimo"
    assert o["monto"] == D("35")  # min_payment, NOT 70
    assert o.get("aviso") == "falta_estado"


# ── (7) Stale cut, unpaid: NOT total under ANY label ──────────────────

def test_unknown_statement_stale_unpaid_not_total():
    """total=3000, stale cut from PREVIOUS cycle (reported=250, unpaid) →
    does NOT create any obligation of 3000 under any label."""
    acc = card(bal="3000", closing=12, due=6,
               last_cut_date=date(2026, 11, 12), last_cut_reported=D("250"),
               paid_since_cut=D("0"))
    obs = mission_obligations([acc], HOY)
    # NO obligation should be 3000 (the total balance)
    for o in obs:
        if o["cuenta"] == "TestCard":
            assert o["monto"] != D("3000"), f"total balance used as {o['tipo']}"
    # The card IS accounted for (minimo with aviso)
    card_obs = [o for o in obs if o["cuenta"] == "TestCard"]
    assert len(card_obs) >= 1
    minimo = [o for o in card_obs if o["tipo"] == "minimo"]
    assert len(minimo) == 1
    assert minimo[0].get("aviso") == "falta_estado"


def test_unknown_statement_stale_unpaid_no_corte_total():
    """Stale unpaid cut does NOT produce a corte for the full balance either."""
    acc = card(bal="3000", closing=12, due=6,
               last_cut_date=date(2026, 11, 12), last_cut_reported=D("250"),
               paid_since_cut=D("0"))
    obs = mission_obligations([acc], HOY)
    cortes = [o for o in obs if o["cuenta"] == "TestCard" and o["tipo"] == "corte"]
    for c in cortes:
        assert c["monto"] != D("3000"), "total balance used as corte"


# ── (8) Overdue minimum + unknown statement → immediate ───────────────

def test_overdue_minimum_with_unknown_statement():
    """Statement minimum was due and not paid → immediate obligation, even if statement unknown."""
    acc = card(bal="3000", closing=12, due=6,
               last_cut_date=date(2026, 11, 12), last_cut_reported=D("250"),
               paid_since_cut=D("0"),
               statement_minimum=D("50"),
               statement_due=date(2026, 12, 6))  # due already passed (HOY=Dec 14)
    obs = mission_obligations([acc], HOY)
    card_obs = [o for o in obs if o["cuenta"] == "TestCard"]
    # Must have an obligation for the overdue minimum
    overdue = [o for o in card_obs if o["monto"] == D("50") or o.get("vencido")]
    assert len(overdue) >= 1, f"overdue minimum not found, got {card_obs}"
    # And it's immediate (action date = today)
    assert any(o["fecha_accion"] == HOY for o in overdue), "overdue minimum not immediate"


# ── (9) Full mission: unknown doesn't steal cash from avalanche ───────

def test_mission_unknown_statement_does_not_block_avalanche():
    """With an unknown statement, the avalanche targets the highest-APR debt exactly."""
    stale_card = card(name="StaleCard", bal="3000", rate="22", closing=12, due=6,
                      last_cut_date=date(2026, 11, 12), last_cut_reported=D("250"),
                      paid_since_cut=D("0"))
    high_apr = MissionAccount(name="HighAPR", balance=D("5000"), interest_rate=D("32"),
                              min_payment=D("200"), debt_subtype="personal_loan", due_day=5)
    r = get_daily_mission([stale_card, high_apr], D("6000"), D("1000"), INCOME, [], today=HOY)

    # StaleCard must NOT have an estado/corte of 3000
    for o in r["obligaciones"]:
        if o["cuenta"] == "StaleCard":
            assert o["monto"] != D("3000"), f"total balance used as {o['tipo']} in mission"

    # StaleCard should have a minimo with aviso
    stale_obs = [o for o in r["obligaciones"] if o["cuenta"] == "StaleCard" and o["tipo"] == "minimo"]
    assert len(stale_obs) >= 1

    # Avalanche must target HighAPR (32%) exactly — not "either"
    assert r["objetivo"] == "HighAPR"
    assert r["mision"]["cuenta"] == "HighAPR"


# ── (10) Sync: record cut → mission uses it ───────────────────────────

def test_after_sync_mission_uses_real_statement():
    """After syncing the real statement, the mission uses it, not the minimum."""
    # Before sync: unknown → minimum
    acc_before = card(bal="3000", closing=12, due=6)
    obs_before = mission_obligations([acc_before], HOY)
    before = [o for o in obs_before if o["cuenta"] == "TestCard"]
    assert before[0]["tipo"] == "minimo"

    # After sync: known → real statement
    acc_after = card(bal="3000", closing=12, due=6,
                     last_cut_date=date(2026, 12, 12), last_cut_reported=D("250"))
    obs_after = mission_obligations([acc_after], HOY)
    after = [o for o in obs_after if o["cuenta"] == "TestCard"]
    assert after[0]["tipo"] == "estado"
    assert after[0]["monto"] == D("250")


def test_resync_same_cycle_idempotent():
    """Re-syncing the same cycle uses the latest data, doesn't create extra obligations."""
    acc = card(bal="3000", closing=12, due=6,
               last_cut_date=date(2026, 12, 12), last_cut_reported=D("300"))
    obs = mission_obligations([acc], HOY)
    card_obs = [o for o in obs if o["cuenta"] == "TestCard"]
    assert len(card_obs) == 1
    assert card_obs[0]["monto"] == D("300")


# ── V4 probes: date positions BEFORE the cut (HOY < closing_day) ─────

# All probes use Dec 8 (before cut day 12). V3 only tested Dec 14 (after cut).
ANTES = date(2026, 12, 8)


def test_probe1_before_cut_unknown_statement_reserves_minimum_not_total():
    """Probe 1 (Dec 8, before cut): no CutHistory → minimum + aviso, NOT total.
    V3 bug: fell through to rest=a.balance → estado/proyectado of 3000."""
    acc = card(bal="3000", closing=12, due=6)
    obs = mission_obligations([acc], ANTES)
    card_obs = [o for o in obs if o["cuenta"] == "TestCard"]
    assert len(card_obs) == 1
    o = card_obs[0]
    assert o["tipo"] == "minimo"
    assert o["monto"] == D("35")  # min_payment, NOT 3000
    assert o.get("aviso") == "falta_estado"


def test_probe2_before_cut_stale_unpaid_overdue_is_immediate():
    """Probe 2 (Dec 8, before cut): old cut Nov 12 reported 500, stmt_min 50,
    stmt_due Dec 6 (past) → overdue minimum of 50 immediately, NOT corte of 3000.
    V3 bug: fell to rest=a.balance → corte 3000 motivo interes."""
    acc = card(bal="3000", closing=12, due=6,
               last_cut_date=date(2026, 11, 12), last_cut_reported=D("500"),
               paid_since_cut=D("0"),
               statement_minimum=D("50"),
               statement_due=date(2026, 12, 6))
    obs = mission_obligations([acc], ANTES)
    card_obs = [o for o in obs if o["cuenta"] == "TestCard"]
    assert len(card_obs) == 1
    o = card_obs[0]
    assert o["tipo"] == "minimo"
    assert o["monto"] == D("50")
    assert o.get("vencido") is True
    assert o["fecha_accion"] == ANTES  # immediate
    # NOT a corte of 3000
    assert not [x for x in obs if x["cuenta"] == "TestCard" and x["tipo"] == "corte"]


def test_probe3_known_zero_statement_with_minimum_reserves_nothing():
    """Probe 3: known $0 statement with statement_minimum=35 → nothing owed.
    V3 bug: reserved 35 (the minimum) even though the statement is $0."""
    acc = card(bal="500", closing=12, due=6,
               last_cut_date=date(2026, 12, 12), last_cut_reported=D("0"),
               statement_minimum=D("35"))
    obs = [o for o in mission_obligations([acc], HOY) if o["cuenta"] == "TestCard"]
    # $0 statement = nothing owed for this vencimiento
    assert obs == [], f"expected no obligation for $0 statement, got {obs}"


def test_probe4_unknown_with_zero_minimum_still_has_aviso():
    """Probe 4: unknown statement, engine_minimum=0 → no monetary obligation but
    aviso still appears in get_daily_mission response.
    V3 bug: empty obligations AND no aviso."""
    acc = card(bal="1000", closing=12, due=6, mn="0", engine_minimum=D("0"))
    r = get_daily_mission([acc], D("5000"), D("1000"), INCOME, [], today=HOY)
    # No monetary obligation (minimum is $0)
    card_obs = [o for o in r["obligaciones"] if o["cuenta"] == "TestCard"]
    assert card_obs == [] or all(o["monto"] == D("0") for o in card_obs)
    # But the aviso IS present
    aviso_names = [a["cuenta"] for a in r["avisos"]]
    assert "TestCard" in aviso_names, "unknown statement with $0 min should still warn"


# ── Avisos in mission response ────────────────────────────────────────

def test_mission_response_contains_avisos_for_unknown():
    """get_daily_mission response has avisos list for cards with unknown statements."""
    unknown = card(name="Unknown", bal="2000", closing=12, due=6)
    known = card(name="Known", bal="1000", closing=15, due=10,
                 last_cut_date=date(2026, 12, 15), last_cut_reported=D("500"))
    r = get_daily_mission([unknown, known], D("6000"), D("1000"), INCOME, [], today=HOY)
    assert "avisos" in r
    aviso_names = [a["cuenta"] for a in r["avisos"]]
    assert "Unknown" in aviso_names
    assert "Known" not in aviso_names


# ── Probe 5: Real API sync (POST /api/cuts → mission uses statement) ──

def test_api_sync_cut_then_mission_uses_real_statement(client, monkeypatch):
    """Full round-trip: create account → dashboard shows aviso (unknown) →
    POST /api/cuts with the real statement → dashboard uses it. Re-POST = no duplicate."""
    from sqlmodel import Session, select
    import database, helpers
    from auth import get_current_user_id
    from main import app
    from models import Account, CutHistory

    U = "deadbeef-dead-4ead-bead-deadbeefdead"
    H = {"Authorization": "Bearer x"}

    # Seed a credit card (no CutHistory) + checking account for liquid cash
    with Session(database.engine) as s:
        for row in s.exec(select(CutHistory).where(CutHistory.user_id == U)).all():
            s.delete(row)
        for row in s.exec(select(Account).where(Account.user_id == U)).all():
            s.delete(row)
        s.commit()
        chk = Account(user_id=U, name="Checking", type="checking", balance=6000, interest_rate=0, min_payment=0)
        a = Account(user_id=U, name="SyncVisa", type="debt", balance=3000, interest_rate=24.99,
                    min_payment=35, debt_subtype="credit_card", closing_day=12, due_day=6)
        s.add(chk)
        s.add(a)
        s.commit()
        s.refresh(a)
        aid = a.id

    app.dependency_overrides[get_current_user_id] = lambda: U
    monkeypatch.setattr(helpers, "today", lambda: HOY)  # restored after the test (a bare assignment leaked into the rest of the suite)
    try:
        # 1. Before sync: dashboard shows aviso for unknown statement
        dash = client.get("/api/dashboard", headers=H).json()
        aviso_names = [av["cuenta"] for av in dash["mision"].get("avisos", [])]
        assert "SyncVisa" in aviso_names, "unknown statement should produce aviso"

        # 2. POST /api/cuts — record the real statement
        r = client.post("/api/cuts", headers=H, json={
            "account_id": aid, "cut_date": "2026-12-12",
            "reported_balance": 250, "source": "operador-ia",
            "statement_minimum": 35, "statement_due_date": "2027-01-06"
        })
        assert r.status_code == 200 and r.json()["created"] is True

        # 3. After sync: dashboard uses the real statement ($250), no aviso
        dash2 = client.get("/api/dashboard", headers=H).json()
        visa_obs = [o for o in dash2["mision"]["obligaciones"] if o["cuenta"] == "SyncVisa"]
        assert len(visa_obs) == 1
        assert visa_obs[0]["tipo"] == "estado"
        assert visa_obs[0]["monto"] == 250
        aviso_names2 = [av["cuenta"] for av in dash2["mision"].get("avisos", [])]
        assert "SyncVisa" not in aviso_names2, "known statement should NOT produce aviso"

        # 4. Re-POST same cycle = update, not duplicate
        r2 = client.post("/api/cuts", headers=H, json={
            "account_id": aid, "cut_date": "2026-12-12",
            "reported_balance": 300, "source": "operador-ia"
        })
        assert r2.status_code == 200 and r2.json()["created"] is False
        with Session(database.engine) as s:
            count = len(s.exec(select(CutHistory).where(
                CutHistory.account_id == aid, CutHistory.cut_date == date(2026, 12, 12))).all())
            assert count == 1, "upsert should not duplicate"

        # Dashboard now reflects updated $300
        dash3 = client.get("/api/dashboard", headers=H).json()
        visa_obs3 = [o for o in dash3["mision"]["obligaciones"] if o["cuenta"] == "SyncVisa"]
        assert visa_obs3[0]["monto"] == 300
    finally:
        app.dependency_overrides.pop(get_current_user_id, None)
        with Session(database.engine) as s:
            for row in s.exec(select(CutHistory).where(CutHistory.user_id == U)).all():
                s.delete(row)
            for row in s.exec(select(Account).where(Account.user_id == U)).all():
                s.delete(row)
            s.commit()

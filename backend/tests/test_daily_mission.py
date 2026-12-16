"""Plan-Obligaciones: one daily mission (velocity_engine.get_daily_mission) for
Inicio and the Plan. Obligations first (loan payment, statement, corte en cero),
then the avalanche attack with what is left. No invented salary, no phantom
due day, no double-counted minimums, never a silent $0 attack."""
from datetime import date, timedelta
from decimal import Decimal
import json

import pytest
from sqlmodel import Session, select

import database
from auth import get_current_user_id
from helpers import build_daily_mission
from main import app
from models import Account, CashflowItem, CutHistory, Subscription, Transaction
from velocity_engine import MissionAccount, get_daily_mission, mission_obligations

TODAY = date(2026, 11, 10)
D = Decimal
INCOME = [{"name": "Nómina", "amount": D("3000"), "dates": {date(2026, 11, 28)}}]


def card(name="Chase", bal="1000", rate="24", mn="200", closing=None, due=None, **kw):
    return MissionAccount(name=name, balance=D(bal), interest_rate=D(rate), min_payment=D(mn),
                          debt_subtype="credit_card", closing_day=closing, due_day=due, **kw)


def loan(name="Auto", bal="20000", mn="641.12", due=11):
    return MissionAccount(name=name, balance=D(bal), interest_rate=D("5"), min_payment=D(mn),
                          debt_subtype="auto_loan", due_day=due)


# ── Card states are exclusive ────────────────────────────────

def test_before_the_cut_in_grace_the_statement_is_paid_in_full_on_its_due_date_not_before():
    # statement of Oct 21 was due Nov 5 (past): the Nov 21 cut is optional (grace kept, no limit known),
    # so the cycle owes the statement it produces, in full, on Dec 5 — never a cut to $0 (bug Amex 2026-12-12)
    # V4: known $0 from Oct 21 (previous cycle paid) so the projected statement works.
    [o] = mission_obligations([card(closing=21, due=5,
                                    last_cut_date=date(2026, 10, 21), last_cut_reported=D("0"))], TODAY)
    assert (o["tipo"], o["monto"], o["fecha_accion"], o["fecha_evento"]) == ("estado", D("1000"), date(2026, 12, 5), date(2026, 12, 5))
    assert o["proyectado"] is True


def test_before_the_cut_out_of_grace_pay_the_full_balance_by_cut_minus_2():
    # the Oct 21 statement ($1,000) was due Nov 5 and nothing was paid: the card revolves, so a $0 cut saves interest
    acc = card(closing=21, due=5, last_cut_date=date(2026, 10, 21), last_cut_reported=D("1000"))
    [o] = mission_obligations([acc], TODAY)
    assert (o["tipo"], o["monto"], o["fecha_accion"], o["fecha_evento"]) == ("corte", D("1000"), date(2026, 11, 19), date(2026, 11, 21))
    assert o["copy"] == "Deja la Chase en $0 — paga a más tardar el 19 de noviembre para que reporte $0 el 21 de noviembre"


def test_after_the_cut_the_statement_is_reported_minus_payments_since_and_never_both():
    acc = card(name="Amex", bal="2500", closing=5, due=28, last_cut_date=date(2026, 11, 5),
               last_cut_reported=D("1679.27"), paid_since_cut=D("300"))
    obs = mission_obligations([acc], TODAY)
    assert [o["tipo"] for o in obs] == ["estado"]  # the Dec 5 cut is inside the window, but states are exclusive
    assert obs[0]["monto"] == D("1379.27") and obs[0]["fecha_evento"] == date(2026, 11, 28)
    assert obs[0]["copy"] == "Paga el estado de la Amex ($1,379.27) antes del 28 de noviembre"


def test_after_the_cut_without_cut_history_reserves_minimum_with_aviso():
    # V3: no CutHistory → statement unknown → only the minimum + aviso (was full balance as "estado")
    [o] = mission_obligations([card(name="Amex", bal="1679.27", closing=5, due=28)], TODAY)
    assert (o["tipo"], o["monto"]) == ("minimo", D("200"))
    assert o.get("aviso") == "falta_estado"


def test_a_zero_cut_covers_the_statement_and_the_next_cut_is_optional():
    # in grace: the Dec 5 cut is not an obligation and its statement is due Dec 28, outside the window
    acc = card(closing=5, due=28, last_cut_date=date(2026, 11, 5), last_cut_reported=D("0"))
    assert mission_obligations([acc], TODAY) == []


def test_loan_payment_on_its_real_due_day():
    [o] = mission_obligations([loan()], TODAY)
    assert (o["tipo"], o["monto"], o["fecha_evento"]) == ("prestamo", D("641.12"), date(2026, 11, 11))
    assert o["copy"] == "Reserva el pago de la Auto ($641.12) para el 11 de noviembre"


# ── Reserve, attack, mission ─────────────────────────────────

def test_obligation_in_the_window_is_not_counted_twice_in_safe_equity():
    big = card(name="Visa", bal="10000", rate="12", mn="200")  # no dates: no obligation, no bill
    r = get_daily_mission([loan(), big], D("5000"), D("1000"), INCOME, [], today=TODAY)
    assert r["reserva"] == D("641.12")
    # liquid − reserve − shield, exactly: the loan's minimum is not billed again in the simulation
    assert r["ataque"] == D("3358.88")
    assert r["mision"]["tipo"] == "prestamo"  # the obligation is the mission; the attack is what is left


def test_without_income_there_is_no_attack_and_only_obligations_show():
    r = get_daily_mission([loan(), card(name="Visa", bal="10000", rate="12")], D("5000"), D("1000"), [], [], today=TODAY)
    assert r["ataque"] == D("0") and r["mision"]["tipo"] == "prestamo"
    r = get_daily_mission([card(name="Visa", bal="10000", rate="12")], D("5000"), D("1000"), [], [], today=TODAY)
    assert r["mision"] is None and r["ataque"] == D("0")


def test_owner_data_first_obligation_covered_is_the_headline_and_the_statement_waits_for_its_due_date():
    # 10-nov: liquid $1,915.32 · car $641.12 on the 11th · Amex $1,679.27 cut on the 12th (optional: in grace).
    # Before the bug fix the Nov 12 cut was a "$0 by Nov 10" obligation that did not fit and degraded. Now the
    # cycle owes the statement that cut produces, in full, on Dec 7; D1 judges it with the cash ON Dec 7
    # (the Nov 28 payday included), so it is covered: no degrade, no faltante.
    # V4: known $0 from Oct 12 (previous cycle paid) so the projected statement works.
    amex = card(name="Amex", bal="1679.27", closing=12, due=7,
                last_cut_date=date(2026, 10, 12), last_cut_reported=D("0"))
    r = get_daily_mission([amex, loan(due=11)], D("1915.32"), D("1000"), INCOME, [], today=TODAY)
    assert (r["mision"]["tipo"], r["mision"]["cuenta"]) == ("prestamo", "Auto")  # due tomorrow: urgent
    assert r["faltante"] is None and r["degradadas"] == []
    [m] = [o for o in r["obligaciones"] if o["cuenta"] == "Amex"]
    assert (m["tipo"], m["monto"], m["fecha_accion"]) == ("estado", D("1679.27"), date(2026, 12, 7))
    # today's attack never counts dated paydays (Fabian 2026-11-25): 1,915.32 − 2,320.39 reserve − shield < 0
    assert r["ataque"] == D("0")


def test_a_statement_the_dated_cash_cannot_cover_degrades_to_its_minimum():
    # same data without the Nov 28 payday: the Dec 7 statement cannot be paid in full → its minimum
    # V4: known $0 from Oct 12 (previous cycle paid) so the projected statement works.
    amex = card(name="Amex", bal="1679.27", closing=12, due=7,
                last_cut_date=date(2026, 10, 12), last_cut_reported=D("0"))
    r = get_daily_mission([amex, loan(due=11)], D("1915.32"), D("1000"), [], [], today=TODAY)
    assert r["degradadas"] == [{"cuenta": "Amex", "tipo": "estado", "monto_completo": D("1679.27")}]
    [m] = [o for o in r["obligaciones"] if o["cuenta"] == "Amex"]
    assert (m["tipo"], m["degradada"], m["monto"], m["fecha_accion"]) == ("minimo", "estado", D("200"), date(2026, 12, 7))
    assert m["copy"].startswith("No alcanza para pagar todo el estado de la Amex: paga el mínimo ($200.00) antes del 7 de diciembre")


def test_cash_below_the_first_obligation_makes_the_faltante_the_headline():
    # D1: the shield stays intact, so with $500 (below the $1,000 shield) the whole $641.12 is missing
    r = get_daily_mission([loan(due=11)], D("500"), D("1000"), INCOME, [], today=TODAY)
    assert (r["mision"]["tipo"], r["mision"]["monto"], r["mision"]["obligacion"]) == ("faltante", D("641.12"), "prestamo")
    assert r["faltante"] == r["mision"]


def test_everything_covered_means_no_faltante():
    r = get_daily_mission([loan(due=11)], D("5000"), D("1000"), INCOME, [], today=TODAY)
    assert r["mision"]["tipo"] == "prestamo" and r["faltante"] is None


def test_account_without_due_day_has_no_obligation_on_the_15th():
    no_due = loan(due=None)
    r = get_daily_mission([no_due], D("5000"), D("1000"), INCOME, [], today=TODAY)
    assert r["obligaciones"] == []
    # nothing billed on a default day: attack = liquid − shield
    assert r["ataque"] == D("4000.00") and r["mision"]["tipo"] == "avalancha"


def test_no_obligations_means_avalanche_on_the_highest_apr():
    r = get_daily_mission([card(name="Visa", bal="800", rate="29"), card(name="Upstart", bal="5000", rate="20", mn="900")],
                          D("3000"), D("1000"), INCOME, [], today=TODAY)
    assert (r["mision"]["tipo"], r["mision"]["cuenta"], r["mision"]["monto"]) == ("avalancha", "Visa", D("800"))


# ── HTTP: one source for Inicio and Plan ─────────────────────

A = "0b0b0b0b-0b0b-4b0b-a0b0-0b0b0b0b0b0b"
H = {"Authorization": "Bearer x"}


@pytest.fixture(autouse=True)
def clean():
    yield
    app.dependency_overrides.pop(get_current_user_id, None)
    with Session(database.engine) as s:
        for model in (Transaction, CutHistory, CashflowItem, Account, Subscription):
            for row in s.exec(select(model).where(model.user_id == A)).all():
                s.delete(row)
        s.commit()


def seed(income=None, liquid="5000"):
    app.dependency_overrides[get_current_user_id] = lambda: A
    t = date.today()
    with Session(database.engine) as s:
        s.add(Subscription(user_id=A, plan="accelerator", status="active"))
        s.add(Account(user_id=A, name="Cheques", type="checking", balance=D(liquid)))
        # a loan due in 3 days: always an obligation in the window
        s.add(Account(user_id=A, name="Auto", type="debt", balance=D("20000"), interest_rate=D("5"), min_payment=D("641.12"),
                      debt_subtype="auto_loan", interest_type="fixed", due_day=(t + timedelta(days=3)).day))
        s.add(Account(user_id=A, name="Upstart", type="debt", balance=D("8000"), interest_rate=D("22"), min_payment=D("300"),
                      debt_subtype="personal_loan_revolving"))
        if income:
            s.add(income)
        s.commit()


def get(client, url):
    return client.get(url, headers=H).json()


def test_inicio_and_plan_expose_the_same_mission(client):
    seed(CashflowItem(user_id=A, name="Nómina", amount=D("2400"), category="Ingreso", is_income=True,
                      frequency="biweekly", day_of_week=4))
    dash, plan = get(client, "/api/dashboard"), get(client, "/api/strategy/command-center")
    assert dash["mision"] == plan["mision"]
    # the loan is due in 3 days (not urgent): it stays reserved and today's move is the avalanche
    assert dash["mision"]["obligaciones"][0]["tipo"] == "prestamo"
    assert dash["mision"]["mision"]["tipo"] == "avalancha"
    assert dash["attack_equity"] == plan["mision"]["ataque"] > 0


def test_biweekly_income_flagged_is_income_counts_in_inicio(client):
    seed(CashflowItem(user_id=A, name="Nómina", amount=D("2400"), category="Ingreso", is_income=True,
                      frequency="biweekly", day_of_week=4))
    dash = get(client, "/api/dashboard")
    cal = get(client, "/api/calendar/events")  # the old safe-equity "calendar" field is gone (misión 17)
    assert any(i["nombre"] == "Nómina" for day in cal["dias"] for i in day["ingresos"])
    assert dash["attack_equity"] > 0  # the income is real, so there is an attack after the reserve


def test_user_without_income_gets_no_attack_and_never_an_invented_salary(client):
    seed()
    dash, plan = get(client, "/api/dashboard"), get(client, "/api/strategy/command-center")
    assert dash["attack_equity"] == 0 and plan["morning_briefing"] is None
    assert plan["mision"]["mision"]["tipo"] == "prestamo"
    for body in (dash, plan):
        text = json.dumps(body)
        assert "Salary" not in text


def test_statement_uses_cut_history_minus_payments_recorded_after_it(client):
    seed()
    t = date.today()
    with Session(database.engine) as s:
        closing = (t - timedelta(days=2)).day
        due = (t + timedelta(days=20)).day
        amex = Account(user_id=A, name="Amex", type="debt", balance=D("2500"), interest_rate=D("27"), min_payment=D("80"),
                       debt_subtype="credit_card", closing_day=closing, due_day=due)
        s.add(amex); s.commit(); s.refresh(amex)
        cut = t - timedelta(days=2)
        s.add(CutHistory(user_id=A, account_id=amex.id, cut_date=cut, reported_balance=D("1679.27")))
        s.add(Transaction(user_id=A, account_id=amex.id, date=(cut + timedelta(days=1)).isoformat(), amount=D("179.27"),
                          description="Pago", category="payment"))
        s.add(Transaction(user_id=A, account_id=amex.id, date=(cut - timedelta(days=1)).isoformat(), amount=D("999"),
                          description="Pago anterior al corte", category="payment"))
        s.commit()
        accounts = s.exec(select(Account).where(Account.user_id == A)).all()
        r = build_daily_mission(s, A, accounts)
    [estado] = [o for o in r["obligaciones"] if o["cuenta"] == "Amex"]
    assert (estado["tipo"], estado["monto"]) == ("estado", D("1500.00"))


# ── Order: contractual due dates beat a cut's action date ────

def test_loan_due_tomorrow_beats_a_card_cutting_in_two_days():
    t = TODAY
    tomorrow, in_two = t + timedelta(days=1), t + timedelta(days=2)
    # 50% utilization: the cut is an obligation (down to 10%); action = max(today, cut − 2) = today
    # V4: known $0 from Oct 12 so the corte/projected logic runs.
    chase = card(closing=in_two.day, due=5, credit_limit=D("2000"),
                 last_cut_date=date(2026, 10, 12), last_cut_reported=D("0"))
    r = get_daily_mission([chase, loan(due=tomorrow.day)], D("10000"), D("1000"), INCOME, [], today=t)
    assert [o["tipo"] for o in r["obligaciones"]] == ["prestamo", "corte", "estado"]
    assert r["mision"]["tipo"] == "prestamo"


def test_owner_like_data_car_on_the_11th_before_the_amex_cut_on_the_12th():
    # V4: known $0 from Oct 12 (previous cycle paid) so the projected statement works.
    amex = card(name="Amex Gold", bal="1679.27", closing=12, due=7,
                last_cut_date=date(2026, 10, 12), last_cut_reported=D("0"))
    r = get_daily_mission([amex, loan(due=11)], D("5000"), D("1000"), INCOME, [], today=date(2026, 11, 10))
    # the Nov 12 cut is optional (grace): what is owed is its statement, in full, on Dec 7
    assert [(o["cuenta"], o["tipo"], o["fecha_evento"]) for o in r["obligaciones"]] == [
        ("Auto", "prestamo", date(2026, 11, 11)), ("Amex Gold", "estado", date(2026, 12, 7))]
    assert r["mision"]["cuenta"] == "Auto"

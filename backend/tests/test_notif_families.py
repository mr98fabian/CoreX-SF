"""Notice families (misión 2026-12-19-notif-familias, N3): plan (corte, mision) and progreso
(celebracion, dia_paga). One notice a day PER FAMILY across push + e-mail, the user's switch per
family on top of the per-channel ones, and the payday notice: on the user's payday weekday, a
congratulation that hangs on ONE real number (% of the debt already paid off, from registered
payments) plus the day's move when the mission has an amount — and nothing at all without that
number."""
import json
import re
from datetime import date, datetime, timedelta, timezone
from decimal import Decimal, ROUND_DOWN

import pytest
from sqlmodel import Session, select

import database
import email_engine
import helpers
import push_engine
from auth import get_current_user_id
from main import app
from models import (Account, CoachProfile, CutHistory, EmailLog, PushDevice, PushLog, Subscription, Transaction,
                    UserSettings)

U = "90909090-9090-4909-a909-909090909090"
TZ = "America/Chicago"
DAY = date(2026, 11, 23)  # a Monday: weekday 0
ADDRESS = "families@example.com"


def at(hour, day=DAY):
    from zoneinfo import ZoneInfo
    return datetime(day.year, day.month, day.day, hour, 5, tzinfo=ZoneInfo(TZ)).astimezone(timezone.utc)


class FCM:
    def __init__(self, result="ok"):
        self.sent, self.result = [], result

    async def __call__(self, token, title, body, data):
        self.sent.append({"title": title, "body": body, "data": data})
        return self.result


class Mailer:
    def __init__(self):
        self.sent = []

    async def __call__(self, to, mail):
        self.sent.append(mail)
        return "sent", "re_1"


async def lookup(user_id):
    return ADDRESS


_REAL_MISSION = helpers.build_daily_mission


@pytest.fixture
def env(monkeypatch):
    for k in ("RESEND_API_KEY", "EMAIL_FROM", "EMAIL_DRY_RUN"):
        monkeypatch.delenv(k, raising=False)
    monkeypatch.setenv("FIREBASE_SERVICE_ACCOUNT_JSON", json.dumps({"client_email": "f@x.iam", "private_key": "k", "project_id": "korex"}))
    monkeypatch.setattr(helpers, "build_daily_mission", lambda *a, **k: {**_REAL_MISSION(*a, **k), "mision": None})
    yield monkeypatch
    app.dependency_overrides.pop(get_current_user_id, None)
    with Session(database.engine) as s:
        for model in (CutHistory, EmailLog, PushLog, PushDevice, Transaction, Account, UserSettings, Subscription, CoachProfile):
            for row in s.exec(select(model).where(model.user_id == U)).all():
                s.delete(row)
        s.commit()


def login():
    app.dependency_overrides[get_current_user_id] = lambda: U


def settings(push=True, email=True, plan=True, progreso=True):
    with Session(database.engine) as s:
        s.add(UserSettings(user_id=U, push_enabled=push, email_enabled=email, notify_plan=plan, notify_progreso=progreso,
                           language="es", timezone=TZ))
        s.commit()


def device(language="es"):
    with Session(database.engine) as s:
        s.add(PushDevice(user_id=U, fcm_token=f"tok-fam-{language}", timezone=TZ, language=language))
        s.commit()


def _cash():
    with Session(database.engine) as s:
        if not s.exec(select(Account).where(Account.user_id == U, Account.type == "checking")).first():
            s.add(Account(user_id=U, name="Cheques", type="checking", balance=Decimal("5000")))
            s.commit()


def card(name="Visa Oro", balance="430.00", closing=25):
    """A revolving card (cut in 2 days from DAY when closing=25): the plan family's corte."""
    with Session(database.engine) as s:
        a = Account(user_id=U, name=name, type="debt", balance=Decimal(balance), interest_rate=Decimal("24"),
                    min_payment=Decimal("35"), closing_day=closing, debt_subtype="credit_card")
        s.add(a); s.commit(); s.refresh(a)
        if closing and Decimal(balance) > 0:
            s.add(CutHistory(user_id=U, account_id=a.id, cut_date=DAY - timedelta(days=29),
                             reported_balance=Decimal(balance), statement_due_date=DAY - timedelta(days=4)))
            s.commit(); s.refresh(a)
    if Decimal(balance) > 0:
        _cash()
    return a.id


def pay(account_id, amount, when=DAY - timedelta(days=20), category="payment"):
    with Session(database.engine) as s:
        s.add(Transaction(user_id=U, account_id=account_id, date=when.isoformat(), amount=Decimal(amount),
                          description="pago", category=category))
        s.commit()


def paid_off(name="Tarjeta chica"):
    """A debt at $0 paid this week: the progreso family's celebracion."""
    acc = card(name, "0.00", None)
    pay(acc, "120", when=DAY)
    return acc


def payday(weekday=DAY.weekday()):
    with Session(database.engine) as s:
        s.add(CoachProfile(user_id=U, payday_weekday=weekday))
        s.commit()


def set_mission(env, monto="450.00", cuenta="Upstart", on=DAY):
    env.setattr(helpers, "build_daily_mission", lambda *a, **k: {**_REAL_MISSION(*a, **k), "mision": {
        "tipo": "ataque", "cuenta": cuenta, "monto": Decimal(monto), "fecha_accion": on}})


def push_rows():
    with Session(database.engine) as s:
        return s.exec(select(PushLog).where(PushLog.user_id == U)).all()


def email_rows():
    with Session(database.engine) as s:
        return s.exec(select(EmailLog).where(EmailLog.user_id == U)).all()


async def run(hour, fcm=None, day=DAY, mail=None):
    return await push_engine.run_once(now=at(hour, day), send=fcm, mail=mail, address=lookup)


def titles(fcm):
    return [m["title"] for m in fcm.sent]


# ── The families ─────────────────────────────────────────────────────────────────────

def test_every_kind_belongs_to_one_family():
    assert push_engine.FAMILY == {"corte": "plan", "mision": "plan", "celebracion": "progreso", "dia_paga": "progreso"}
    assert set(push_engine.FAMILY) == set(push_engine.PRIORITY) == set(push_engine.TEMPLATES)
    # inside progreso, the payday comes first: it can't be retried tomorrow, a celebration can
    assert push_engine.PRIORITY["dia_paga"] < push_engine.PRIORITY["celebracion"]
    assert push_engine.PRIORITY["corte"] < push_engine.PRIORITY["mision"]


@pytest.mark.anyio
async def test_progreso_off_silences_celebration_and_payday_but_not_the_plan(env):
    settings(progreso=False); device()
    card(closing=25); paid_off(); payday()
    fcm = FCM()
    for hour in range(8, 22):
        await run(hour, fcm)
    assert titles(fcm) == ["Corte en 2 días"]
    assert [(r.kind, r.family) for r in push_rows()] == [("corte", "plan")]


@pytest.mark.anyio
async def test_plan_off_silences_cut_and_mission_but_not_progress(env):
    settings(plan=False); device()
    card(closing=25); paid_off(); set_mission(env)
    fcm = FCM()
    for hour in range(8, 22):
        await run(hour, fcm)
    assert titles(fcm) == ["¡Deuda saldada! 🎉"]
    assert [(r.kind, r.family) for r in push_rows()] == [("celebracion", "progreso")]


@pytest.mark.anyio
async def test_both_families_off_means_nothing_on_any_channel(env):
    env.setenv("EMAIL_DRY_RUN", "1")
    settings(plan=False, progreso=False); device()
    card(closing=25); paid_off()
    fcm = FCM()
    await run(9, fcm)
    assert fcm.sent == [] and push_rows() == [] and email_rows() == []


@pytest.mark.anyio
async def test_the_channel_switches_still_rule_over_the_families(env):
    env.setenv("RESEND_API_KEY", "re_test_dummy")
    env.setenv("EMAIL_FROM", "KoreX <avisos@korexf.com>")
    settings(push=False, email=False); device()  # both families on, both channels off
    card(closing=25); paid_off()
    fcm, mail = FCM(), Mailer()
    for hour in range(8, 22):
        await run(hour, fcm, mail=mail)
    assert fcm.sent == [] and mail.sent == [] and push_rows() == [] and email_rows() == []


@pytest.mark.anyio
async def test_push_off_email_on_carries_both_families_by_email(env):
    env.setenv("RESEND_API_KEY", "re_test_dummy")
    env.setenv("EMAIL_FROM", "KoreX <avisos@korexf.com>")
    settings(push=False); device()
    card(closing=25); paid_off()
    fcm, mail = FCM(), Mailer()
    await run(9, fcm, mail=mail)
    assert fcm.sent == []
    assert sorted(m["subject"] for m in mail.sent) == ["Deuda saldada: Tarjeta chica llegó a $0",
                                                        "Tu tarjeta Visa Oro corta en 2 días"]
    assert sorted((r.kind, r.family) for r in email_rows()) == [("celebracion", "progreso"), ("corte", "plan")]


# ── Caps per family ──────────────────────────────────────────────────────────────────

@pytest.mark.anyio
async def test_two_families_the_same_day_both_go_out(env):
    settings(); device()
    card(closing=25); paid_off()
    fcm = FCM()
    await run(9, fcm)
    assert titles(fcm) == ["Corte en 2 días", "¡Deuda saldada! 🎉"]
    assert [m["data"]["family"] for m in fcm.sent] == ["plan", "progreso"]
    assert sorted((r.kind, r.family, r.local_date) for r in push_rows()) == [("celebracion", "progreso", DAY), ("corte", "plan", DAY)]
    for hour in range(10, 22):
        await run(hour, fcm)
    assert len(fcm.sent) == 2  # each family spent its one notice


@pytest.mark.anyio
async def test_two_of_the_same_family_only_the_top_one(env):
    settings(); device()
    card(closing=25); set_mission(env, cuenta="Visa Oro", monto="150.00")
    fcm = FCM()
    for hour in range(8, 22):
        await run(hour, fcm)
    assert titles(fcm) == ["Corte en 2 días"]  # corte > mision, both plan: one a day
    assert [r.kind for r in push_rows()] == ["corte"]


@pytest.mark.anyio
async def test_a_failed_family_retries_next_hour_without_blocking_the_other(env):
    settings(); device()
    card(closing=25); paid_off()

    class Flaky(FCM):
        async def __call__(self, token, title, body, data):
            await super().__call__(token, title, body, data)
            return "error" if data["family"] == "plan" and len(self.sent) == 1 else "ok"
    fcm = Flaky()
    await run(9, fcm)
    assert [(r.kind, r.family) for r in push_rows()] == [("celebracion", "progreso")]
    await run(10, fcm)
    assert sorted(r.kind for r in push_rows()) == ["celebracion", "corte"]
    assert titles(fcm) == ["Corte en 2 días", "¡Deuda saldada! 🎉", "Corte en 2 días"]


@pytest.mark.anyio
async def test_push_and_email_still_count_once_per_family(env):
    """The e-mail is the fallback of the same notice: a mailed corte spends the plan family."""
    env.setenv("RESEND_API_KEY", "re_test_dummy")
    env.setenv("EMAIL_FROM", "KoreX <avisos@korexf.com>")
    settings()
    card(closing=25); set_mission(env, cuenta="Visa Oro", monto="150.00")
    mail = Mailer()
    await run(8, mail=mail)  # no phone yet: the corte goes by e-mail
    assert [m["subject"] for m in mail.sent] == ["Tu tarjeta Visa Oro corta en 2 días"]
    device()
    fcm = FCM()
    await run(8, fcm, mail=mail)  # the mission is pending, but plan's one notice is spent
    assert fcm.sent == [] and len(mail.sent) == 1


# ── Payday (dia_paga) ────────────────────────────────────────────────────────────────

def _expected_pct(paid: str, balance: str) -> int:
    """From the fixture's own numbers: payments ÷ (payments + current debt), never rounded up."""
    p, b = Decimal(paid), Decimal(balance)
    return int((p / (p + b) * 100).to_integral_value(rounding=ROUND_DOWN))


@pytest.mark.anyio
async def test_payday_once_with_the_real_number_and_the_days_move(env):
    settings(); device(); payday()
    acc = card(name="Upstart", balance="620.00", closing=None)
    pay(acc, "250.00"); pay(acc, "130.00", category="Debt Payment")
    set_mission(env, monto="450.00", cuenta="Upstart")
    fcm = FCM()
    for hour in range(8, 22):
        await run(hour, fcm)
    pct = _expected_pct("380.00", "620.00")
    assert pct == 38
    payday_msgs = [m for m in fcm.sent if m["data"].get("family") == "progreso"]
    assert payday_msgs == [{"title": "¡Llegó tu paga! 🎉",
                            "body": f"Llevas el {pct}% de tu deuda eliminada. Hoy tu plan mueve $450.00 a Upstart. Vas por buen camino.",
                            "data": {"route": "/dashboard/action-plan", "family": "progreso"}}]
    assert [(r.kind, r.dedup_key) for r in push_rows() if r.family == "progreso"] == [("dia_paga", DAY.isoformat())]
    await run(9, fcm)  # a second pass the same day: no duplicate
    assert len([m for m in fcm.sent if m["data"].get("family") == "progreso"]) == 1


@pytest.mark.anyio
async def test_payday_in_english_and_without_a_move(env):
    settings(); device(language="en"); payday()
    acc = card(name="Upstart", balance="1500.00", closing=None)
    other = card(name="Chase", balance="0.00", closing=None)
    pay(acc, "300.00", when=DAY - timedelta(days=200)); pay(other, "200.00", when=DAY - timedelta(days=90))
    fcm = FCM()
    await run(10, fcm)
    pct = _expected_pct("500.00", "1500.00")
    assert [(m["title"], m["body"]) for m in fcm.sent] == [
        ("Payday! 🎉", f"You've paid off {pct}% of your debt. You're on track.")]


@pytest.mark.anyio
async def test_no_payday_configured_or_another_weekday_means_no_payday_notice(env):
    settings(); device()
    acc = card(name="Upstart", balance="620.00", closing=None)
    pay(acc, "380.00")
    fcm = FCM()
    await run(10, fcm)
    assert fcm.sent == []  # no payday_weekday
    payday(weekday=4)  # Friday; DAY is a Monday
    await run(11, fcm)
    assert fcm.sent == [] and push_rows() == []


@pytest.mark.anyio
async def test_no_real_progress_means_no_payday_notice(env):
    settings(); device(); payday()
    acc = card(name="Upstart", balance="620.00", closing=None)
    set_mission(env, monto="450.00", cuenta="Upstart")
    pay(acc, "-45.00", category="food")  # a purchase is not a payment
    fcm = FCM()
    for hour in range(8, 22):
        await run(hour, fcm)
    assert [m["data"]["family"] for m in fcm.sent] == ["plan"]  # the mission yes, the empty congratulation no
    assert all(r.kind != "dia_paga" for r in push_rows())


@pytest.mark.anyio
async def test_payday_comes_before_a_celebration_which_waits_for_tomorrow(env):
    settings(); device(); payday()
    card(name="Upstart", balance="620.00", closing=None)
    paid_off()  # 120 paid, now at $0 → 120 / (120 + 620) = 16%
    fcm = FCM()
    await run(9, fcm)
    assert titles(fcm) == ["¡Llegó tu paga! 🎉"]
    assert f"Llevas el {_expected_pct('120', '620.00')}% de tu deuda eliminada." in fcm.sent[0]["body"]
    await run(9, fcm, day=DAY + timedelta(days=1))
    assert titles(fcm) == ["¡Llegó tu paga! 🎉", "¡Deuda saldada! 🎉"]


@pytest.mark.anyio
async def test_payday_by_email_with_the_same_number(env):
    env.setenv("RESEND_API_KEY", "re_test_dummy")
    env.setenv("EMAIL_FROM", "KoreX <avisos@korexf.com>")
    settings(); payday()
    acc = card(name="Upstart", balance="620.00", closing=None)
    pay(acc, "380.00")
    mail = Mailer()
    await run(10, mail=mail)
    [m] = mail.sent
    assert m["subject"] == "Llegó tu paga: llevas el 38% de tu deuda eliminada"
    assert "Llevas el 38% de tu deuda eliminada" in m["text"]
    assert [(r.kind, r.family) for r in email_rows()] == [("dia_paga", "progreso")]


def test_the_engine_owns_the_percentage():
    import velocity_engine
    assert velocity_engine.debt_paid_off_pct([Decimal("250"), Decimal("130")], [Decimal("620")]) == Decimal("38")
    assert velocity_engine.debt_paid_off_pct([], [Decimal("620")]) is None
    assert velocity_engine.debt_paid_off_pct([Decimal("0")], [Decimal("620")]) is None
    assert velocity_engine.debt_paid_off_pct([Decimal("100")], [Decimal("0"), Decimal("-5")]) == Decimal("100")


@pytest.mark.parametrize("lang", ["es", "en"])
@pytest.mark.parametrize("movimiento", [True, False])
def test_payday_mail_renders_with_no_leftover_braces(lang, movimiento):
    cand = {"kind": "dia_paga", "vars": {"pct": "38", "move": {"amount": "$450.00", "account": "Upstart"} if movimiento else None}}
    values = push_engine.values_for(cand, lang)
    mail = email_engine.render("dia_paga", lang, values, "/dashboard/action-plan")
    for part in ("subject", "html", "text"):
        assert not re.search(r"{\w+}", mail[part]), part
    assert ("Upstart" in mail["text"]) is movimiento
    assert email_engine.FOOTER[lang][0] in mail["text"]


# ── FCM: the payload carries the family; Android gets one channel per family ─────────

@pytest.mark.anyio
async def test_fcm_sends_each_family_to_its_android_channel(env):
    import httpx
    import routers.google_play as gp
    seen = []

    async def token(info, scope):
        return "access"

    class C:
        def __init__(self, *a, **k): pass
        async def __aenter__(self): return self
        async def __aexit__(self, *a): return False
        async def post(self, url, headers, json):
            seen.append(json["message"])
            return httpx.Response(200, json={})
    env.setattr(gp, "_access_token", token)
    env.setattr(httpx, "AsyncClient", C)
    for family, channel in (("plan", "korex_plan"), ("progreso", "korex_progreso"), (None, "korex_avisos")):
        data = {"route": "/dashboard", **({"family": family} if family else {})}
        assert await push_engine.fcm_send("tok", "t", "b", data) == "ok"
        assert seen[-1]["android"]["notification"]["channel_id"] == channel
        assert seen[-1]["data"].get("family") == family if family else "family" not in seen[-1]["data"]


# ── Preferences endpoints ────────────────────────────────────────────────────────────

def test_family_preferences_default_on_and_partial_update(client, env):
    login()
    assert client.get("/api/push/families").json() == {"plan": True, "progreso": True}
    assert client.put("/api/push/families", json={"progreso": False}).json() == {"plan": True, "progreso": False}
    assert client.put("/api/push/families", json={"plan": False}).json() == {"plan": False, "progreso": False}
    assert client.get("/api/push/families").json() == {"plan": False, "progreso": False}
    with Session(database.engine) as s:
        row = s.exec(select(UserSettings).where(UserSettings.user_id == U)).one()
        assert (row.push_enabled, row.email_enabled) == (True, True)  # the channel switches are untouched


def test_family_preferences_need_a_session(client, env):
    for method, body in (("GET", None), ("PUT", {"plan": False})):
        assert client.request(method, "/api/push/families", json=body).status_code == 401
    assert client.get("/api/push/families", headers={"Authorization": "Bearer kx_some_ai_token"}).status_code == 403


# ── Migration ────────────────────────────────────────────────────────────────────────

def test_families_migration_one_head_up_and_down():
    import importlib.util
    from pathlib import Path
    import sqlalchemy as sa
    from alembic.config import Config
    from alembic.migration import MigrationContext
    from alembic.operations import Operations
    from alembic.script import ScriptDirectory
    backend = Path(__file__).resolve().parents[1]
    script = ScriptDirectory.from_config(Config(str(backend / "alembic.ini")))
    assert len(script.get_heads()) == 1
    spec = importlib.util.spec_from_file_location("mig_fam", next((backend / "alembic" / "versions").glob("b3e7a9d2c5f1_*.py")))
    mig = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mig)
    assert mig.down_revision == "d6f2a8c4e1b9"
    engine = sa.create_engine("sqlite://")
    with engine.begin() as conn:
        conn.execute(sa.text("CREATE TABLE user_settings (id INTEGER PRIMARY KEY, user_id VARCHAR NOT NULL)"))
        conn.execute(sa.text("CREATE TABLE push_log (id INTEGER PRIMARY KEY, kind VARCHAR NOT NULL)"))
        conn.execute(sa.text("CREATE TABLE email_log (id INTEGER PRIMARY KEY, kind VARCHAR NOT NULL)"))
        conn.execute(sa.text("INSERT INTO user_settings (user_id) VALUES ('u')"))
        conn.execute(sa.text("INSERT INTO push_log (kind) VALUES ('corte'), ('mision'), ('celebracion')"))
        conn.execute(sa.text("INSERT INTO email_log (kind) VALUES ('celebracion')"))
        with Operations.context(MigrationContext.configure(conn)):
            mig.upgrade()
        row = conn.execute(sa.text("SELECT notify_plan, notify_progreso FROM user_settings")).one()
        assert (bool(row[0]), bool(row[1])) == (True, True)  # existing users keep every notice
        assert conn.execute(sa.text("SELECT kind, family FROM push_log ORDER BY id")).all() == [
            ("corte", "plan"), ("mision", "plan"), ("celebracion", "progreso")]  # today's caps keep counting
        assert conn.execute(sa.text("SELECT family FROM email_log")).scalar() == "progreso"
    with engine.begin() as conn:
        with Operations.context(MigrationContext.configure(conn)):
            mig.downgrade()
        assert {c["name"] for c in sa.inspect(conn).get_columns("user_settings")} == {"id", "user_id"}
        assert {c["name"] for c in sa.inspect(conn).get_columns("push_log")} == {"id", "kind"}
        assert {c["name"] for c in sa.inspect(conn).get_columns("email_log")} == {"id", "kind"}

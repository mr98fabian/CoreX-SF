"""
Push notices (Android, Firebase Cloud Messaging). The backend decides and sends; the app only
registers its token (routers/push.py) and shows what arrives.

Runs every hour (loop(), started by main.py only when configured) and, per user, in THE USER'S
OWN time zone (the one their phone reported):
  corte        a card of theirs cuts in 2 days with balance > 0          (07:00–21:59, one per card+cut)
  mision       today's mission is still pending                          (08:00 only)
  celebracion  a debt reached $0 (paid down in the last 7 days)          (08:00–21:59, once per debt)
  dia_paga     today is the user's payday (coach_profiles.payday_weekday) (08:00–21:59, once per payday)
               and there is ONE real number of progress: the share of the debt already paid off
               (velocity_engine.debt_paid_off_pct, from registered payments). No number → nothing.

Families (FAMILY): plan = corte, mision · progreso = celebracion, dia_paga.
Anti-spam, always: at most 1 notice per user per local day PER FAMILY (a plan one and a progreso
one may share a day, never two of the same family; priority corte > mision and dia_paga >
celebracion — the payday can't be retried tomorrow, a celebration can); dedup by (user, kind,
key); silence 22:00–07:00; tokens FCM calls invalid are marked dead and never used again; the
user's switches win: per channel (push_enabled / email_enabled) and per family (notify_plan /
notify_progreso). The push payload and push_log/email_log carry the family; Android shows each
family on its own channel (korex_plan / korex_progreso, created by MainActivity).

Copy: TEMPLATES, one per kind in Spanish and English; each device gets the language its app
reported when it registered (routers/push.py), Spanish when it reported none.

Fail-closed: without FIREBASE_SERVICE_ACCOUNT_JSON no push is sent (and nothing is recorded).

E-mail (email_engine.py): whoever push did not cover gets the same notice by e-mail when
user_settings.email_enabled; the 1-a-day cap per family, quiet hours and dedup count both
channels (the e-mail is the fallback of the same notice, never an extra one).
Without RESEND_API_KEY + EMAIL_FROM (and no EMAIL_DRY_RUN) the e-mail channel is skipped.
"""
import asyncio
import calendar
import json
import logging
import os
from datetime import date, datetime, timedelta, timezone
from decimal import Decimal, ROUND_DOWN
from typing import Awaitable, Callable, Optional
from zoneinfo import ZoneInfo

import httpx
from sqlmodel import Session, select

import database
import email_engine
import velocity_engine
from auth import DEMO_USER_ID
from models import Account, CoachProfile, EmailLog, PushDevice, PushLog, Transaction, UserSettings

logger = logging.getLogger("korex.push")

FCM_SCOPE = "https://www.googleapis.com/auth/firebase.messaging"
DEFAULT_TZ = "America/Chicago"
QUIET_FROM, QUIET_UNTIL = 22, 7      # 22:00–07:00 local: never
MISSION_HOUR = 8
ANDROID_CHANNEL = "korex_avisos"  # created by the app (MainActivity): "Avisos de KoreX", high importance
# One Android channel per family (MainActivity creates them). An app too old to have them falls back
# to the manifest's default channel (korex_avisos, AndroidManifest.xml), so nothing gets lost.
ANDROID_CHANNELS = {"plan": "korex_plan", "progreso": "korex_progreso"}
PRIORITY = {"corte": 0, "mision": 1, "dia_paga": 2, "celebracion": 3}
FAMILY = {"corte": "plan", "mision": "plan", "celebracion": "progreso", "dia_paga": "progreso"}
FAMILIES = ("plan", "progreso")
MONTHS_ES = ["enero", "febrero", "marzo", "abril", "mayo", "junio", "julio", "agosto", "septiembre", "octubre",
             "noviembre", "diciembre"]
MONTHS_EN = ["January", "February", "March", "April", "May", "June", "July", "August", "September", "October",
             "November", "December"]
LANGUAGES = ("es", "en")
DEFAULT_LANGUAGE = "es"

# Copy per kind and language: same variables, same tone. {fecha} is rendered per language.
TEMPLATES = {
    "corte": {
        "es": ("Corte en 2 días", "Tu tarjeta {name} corta el {fecha} con saldo {amount}. Paga antes del corte y reporta limpio."),
        "en": ("Statement in 2 days", "Your {name} card closes on {fecha} with a {amount} balance. Pay before it closes and report clean."),
    },
    "mision": {
        "es": ("Tu misión de hoy", "Paga {amount} a {account}. Es el movimiento de hoy."),
        "en": ("Today's mission", "Pay {amount} to {account}. It's today's move."),
    },
    "celebracion": {
        "es": ("¡Deuda saldada! 🎉", "{name} llegó a $0. Una deuda menos."),
        "en": ("Debt paid off! 🎉", "{name} hit $0. One less debt."),
    },
    # {pct}: the real share of debt paid off. {movimiento}: today's move, or "" without one (MOVE).
    "dia_paga": {
        "es": ("¡Llegó tu paga! 🎉", "Llevas el {pct}% de tu deuda eliminada.{movimiento} Vas por buen camino."),
        "en": ("Payday! 🎉", "You've paid off {pct}% of your debt.{movimiento} You're on track."),
    },
}

# The payday's "today's move" sentence, when the day's mission has an amount.
MOVE = {
    "es": " Hoy tu plan mueve {amount} a {account}.",
    "en": " Today your plan moves {amount} to {account}.",
}

# The payday e-mail: (subject, heading, body, button), same variables as the push copy. Registered in
# email_engine.TEMPLATES here because this mission (N3) does not touch email_engine.py, which N1+N2
# are rewriting in parallel. TODO(N1+N2 merge): move this entry into email_engine.TEMPLATES.
EMAIL_TEMPLATES = {
    "dia_paga": {
        "es": ("Llegó tu paga: llevas el {pct}% de tu deuda eliminada", "¡Llegó tu paga!",
               "Llevas el {pct}% de tu deuda eliminada, según los pagos que registraste en KoreX.{movimiento}",
               "Ver mi progreso"),
        "en": ("Payday: you've paid off {pct}% of your debt", "Payday!",
               "You've paid off {pct}% of your debt, going by the payments you registered in KoreX.{movimiento}",
               "See my progress"),
    },
}
for _kind, _copy in EMAIL_TEMPLATES.items():
    email_engine.TEMPLATES.setdefault(_kind, _copy)


def service_account() -> Optional[dict]:
    raw = os.getenv("FIREBASE_SERVICE_ACCOUNT_JSON", "").strip()
    if not raw:
        return None
    try:
        info = json.loads(raw)
    except json.JSONDecodeError:
        logger.error("FIREBASE_SERVICE_ACCOUNT_JSON is not valid JSON")  # never log the value
        return None
    return info if info.get("client_email") and info.get("private_key") and info.get("project_id") else None


def configured() -> bool:
    return service_account() is not None


def _usd(x) -> str:
    return f"${Decimal(str(x)).quantize(Decimal('0.01')):,.2f}"


def _fecha(d: date, language: str = DEFAULT_LANGUAGE) -> str:
    if language == "en":
        return f"{MONTHS_EN[d.month - 1]} {d.day}"
    return f"{d.day} de {MONTHS_ES[d.month - 1]}"


def normalize_language(value: Optional[str]) -> str:
    """'en', 'en-US', 'EN_gb' → 'en'; anything else (or nothing) → 'es'."""
    code = (value or "").strip().lower().replace("_", "-").split("-")[0]
    return code if code in LANGUAGES else DEFAULT_LANGUAGE


def values_for(cand: dict, language: str) -> dict:
    """The candidate's template variables, with the date written in `language`."""
    values = dict(cand["vars"])
    if "fecha" in values:
        values["fecha"] = _fecha(values["fecha"], language)
    if "move" in values:
        move = values.pop("move")
        values["movimiento"] = MOVE[language].format(**move) if move else ""
    return values


def render(cand: dict, language: Optional[str]) -> tuple[str, str]:
    """(title, body) of a candidate in the device's language; unknown or missing → Spanish."""
    lang = normalize_language(language)
    title, body = TEMPLATES[cand["kind"]][lang]
    return title, body.format(**values_for(cand, lang))


def _tz(name: Optional[str]) -> ZoneInfo:
    try:
        return ZoneInfo(name or DEFAULT_TZ)
    except Exception:
        return ZoneInfo(DEFAULT_TZ)


# ── FCM ──────────────────────────────────────────────────────────────────────────────

async def fcm_send(token: str, title: str, body: str, data: dict) -> str:
    """'ok' | 'dead' (token invalid: never again) | 'error' (try again next hour).
    The Android channel follows data["family"]; without one, the original channel."""
    info = service_account()
    if info is None:
        return "error"
    channel = ANDROID_CHANNELS.get(data.get("family"), ANDROID_CHANNEL)
    from routers.google_play import _access_token  # same service-account flow, FCM scope
    try:
        access = await _access_token(info, FCM_SCOPE)
        async with httpx.AsyncClient(timeout=15.0) as c:
            r = await c.post(f"https://fcm.googleapis.com/v1/projects/{info['project_id']}/messages:send",
                             headers={"Authorization": f"Bearer {access}"},
                             json={"message": {"token": token, "notification": {"title": title, "body": body},
                                               "data": {k: str(v) for k, v in data.items()},
                                               "android": {"priority": "high",
                                               "notification": {"channel_id": channel}}}})
    except Exception:
        return "error"
    if r.status_code == 200:
        return "ok"
    status = ""
    try:
        details = r.json().get("error", {}).get("details", [])
        status = next((d.get("errorCode", "") for d in details if d.get("errorCode")), "")
    except Exception:
        pass
    if r.status_code == 404 or status in ("UNREGISTERED", "INVALID_ARGUMENT"):
        return "dead"
    return "error"


Sender = Callable[[str, str, str, dict], Awaitable[str]]


# ── What each user could get now ─────────────────────────────────────────────────────

def _cut_date(closing_day: int, on: date) -> bool:
    return on.day == min(closing_day, calendar.monthrange(on.year, on.month)[1])


def _paid_off_pct(s: Session, user_id: str, accounts: list[Account]) -> Optional[Decimal]:
    """The engine's share of debt paid off, fed with the user's registered debt payments and what
    their debts owe today. None when there is no payment (no real progress to congratulate)."""
    from helpers import is_payment_category
    debts = [a for a in accounts if a.type == "debt"]
    if not debts:
        return None
    rows = s.exec(select(Transaction.amount, Transaction.category).where(
        Transaction.user_id == user_id, Transaction.account_id.in_([a.id for a in debts]))).all()
    return velocity_engine.debt_paid_off_pct([amount for amount, category in rows if is_payment_category(category)],
                                             [a.balance or 0 for a in debts])


def _is_payday(s: Session, user_id: str, today: date) -> bool:
    profile = s.exec(select(CoachProfile).where(CoachProfile.user_id == user_id)).first()
    return profile is not None and profile.payday_weekday is not None and profile.payday_weekday == today.weekday()


def candidates(s: Session, user_id: str, today: date, hour: int) -> list[dict]:
    from helpers import build_daily_mission, filter_active_debt_accounts
    from plan_guard import plan_limit_for
    accounts = s.exec(select(Account).where(Account.user_id == user_id)).all()
    limit = plan_limit_for(s, user_id)
    debts = filter_active_debt_accounts(accounts, limit)
    out: list[dict] = []

    in_two = today + timedelta(days=2)
    cutting = [a for a in debts if a.closing_day and Decimal(str(a.balance or 0)) > 0 and _cut_date(int(a.closing_day), in_two)]
    payday = hour >= MISSION_HOUR and _is_payday(s, user_id, today)
    result = None
    if cutting or hour == MISSION_HOUR or payday:
        try:
            result = build_daily_mission(s, user_id, accounts, limit, today=today)
        except Exception:
            logger.exception("push: mission unavailable for a user")
    # The cut notice says what the MISSION reserves for that cut (misión 17, N-14). A card the cash
    # cannot leave at $0 (D2) gets no "report clean" notice: its minimum is the mission's job.
    cortes = {o["cuenta"]: o for o in (result or {}).get("obligaciones", [])
              if o["tipo"] == "corte" and o["fecha_evento"] == in_two}
    for a in cutting:
        o = cortes.get(a.name)
        if o is None:
            continue
        out.append({"kind": "corte", "key": f"{a.id}:{in_two.isoformat()}",
                    "vars": {"name": a.name, "fecha": in_two, "amount": _usd(o["monto"])},
                    "data": {"route": "/dashboard/accounts/manage", "account_id": a.id}})

    mission = (result or {}).get("mision")
    move = None  # today's move: a pending mission with an amount (never a shortfall)
    if mission and mission.get("tipo") != "faltante" and Decimal(str(mission.get("monto") or 0)) > 0 \
            and mission.get("fecha_accion", today) <= today:
        move = {"amount": _usd(mission["monto"]), "account": mission["cuenta"]}
    if hour == MISSION_HOUR and move:
        out.append({"kind": "mision", "key": today.isoformat(), "vars": dict(move), "data": {"route": "/dashboard"}})

    if payday:
        pct = _paid_off_pct(s, user_id, accounts)
        shown = pct.to_integral_value(rounding=ROUND_DOWN) if pct is not None else None  # never overstate
        if shown is not None and shown >= 1:
            out.append({"kind": "dia_paga", "key": today.isoformat(), "vars": {"pct": str(int(shown)), "move": move},
                        "data": {"route": "/dashboard/action-plan"}})

    if hour >= MISSION_HOUR:
        since = (today - timedelta(days=7)).isoformat()
        for a in accounts:
            if a.type != "debt" or Decimal(str(a.balance or 0)) > 0:
                continue
            paid_recently = s.exec(select(Transaction.id).where(Transaction.user_id == user_id, Transaction.account_id == a.id,
                                                               Transaction.date >= since)).first()
            if paid_recently:
                out.append({"kind": "celebracion", "key": str(a.id), "vars": {"name": a.name}, "data": {"route": "/dashboard/action-plan"}})
    return out


# ── One hourly run ───────────────────────────────────────────────────────────────────

def _spent_today(s: Session, user_id: str, today: date, family: str) -> bool:
    """The family's one notice of the day is spent, whatever channel carried it."""
    if s.exec(select(PushLog.id).where(PushLog.user_id == user_id, PushLog.local_date == today,
                                       PushLog.family == family)).first():
        return True
    return s.exec(select(EmailLog.id).where(EmailLog.user_id == user_id, EmailLog.local_date == today,
                                            EmailLog.family == family,
                                            EmailLog.status.in_(email_engine.COUNTED))).first() is not None


def families_on(settings: Optional[UserSettings]) -> set[str]:
    """The families the user keeps on (no settings row yet: all of them)."""
    if settings is None:
        return set(FAMILIES)
    return {f for f, on in (("plan", settings.notify_plan), ("progreso", settings.notify_progreso)) if on}


def _already_notified(s: Session, user_id: str, cand: dict) -> bool:
    """Dedup across channels: this (kind, key) already reached the user by push or e-mail."""
    if s.exec(select(PushLog.id).where(PushLog.user_id == user_id, PushLog.kind == cand["kind"],
                                       PushLog.dedup_key == cand["key"])).first():
        return True
    return s.exec(select(EmailLog.id).where(EmailLog.user_id == user_id, EmailLog.kind == cand["kind"],
                                            EmailLog.dedup_key == cand["key"],
                                            EmailLog.status.in_(email_engine.COUNTED))).first() is not None


async def run_once(now: Optional[datetime] = None, send: Optional[Sender] = None,
                   mail: Optional[email_engine.Mailer] = None,
                   address: Optional[email_engine.AddressLookup] = None) -> dict:
    """One evaluation of every user. Channel per user: push when they have a live phone and push
    on; e-mail when email_enabled and push did not cover the notice. One notice a day per family."""
    push_on, email_on = configured(), email_engine.active()
    if not push_on and not email_on:
        return {"skipped": "not configured"}
    send = send or fcm_send
    address = address or email_engine.auth_address
    now = (now or datetime.now(timezone.utc)).astimezone(timezone.utc)
    stats = {"sent": 0, "dead": 0, "users": 0, "emailed": 0, "email_errors": 0}
    with Session(database.engine) as s:
        by_user: dict[str, list[PushDevice]] = {}
        if push_on:
            for d in s.exec(select(PushDevice).where(PushDevice.dead_at == None)).all():  # noqa: E711
                by_user.setdefault(d.user_id, []).append(d)
        if email_on:
            for uid in s.exec(select(UserSettings.user_id).where(UserSettings.email_enabled == True)).all():  # noqa: E712
                by_user.setdefault(uid, [])
        for user_id, devs in by_user.items():
            if user_id == DEMO_USER_ID:
                continue
            stats["users"] += 1
            settings = s.exec(select(UserSettings).where(UserSettings.user_id == user_id)).first()
            push_ok = push_on and bool(devs) and (settings is None or settings.push_enabled)
            email_ok = email_on and settings is not None and settings.email_enabled
            if not push_ok and not email_ok:
                continue
            wanted = families_on(settings)
            if not wanted:
                continue
            tz_name = max(devs, key=lambda d: d.last_seen_at).timezone if devs else settings.timezone
            local = now.astimezone(_tz(tz_name))
            today, hour = local.date(), local.hour
            if hour >= QUIET_FROM or hour < QUIET_UNTIL:
                continue
            open_families = {f for f in wanted if not _spent_today(s, user_id, today, f)}
            if not open_families:
                continue  # every family's one notice is spent, by either channel
            tried: set[str] = set()
            for cand in sorted(candidates(s, user_id, today, hour), key=lambda c: PRIORITY[c["kind"]]):
                family = FAMILY[cand["kind"]]
                if family not in open_families or family in tried:
                    continue
                if _already_notified(s, user_id, cand):
                    continue
                tried.add(family)  # one candidate per family per run: its top one (or a retry next hour)
                data = {**cand["data"], "family": family}
                delivered = False
                if push_ok:
                    for d in devs:
                        title, body = render(cand, d.language)  # each phone in its own app language
                        result = await send(d.fcm_token, title, body, data)
                        if result == "ok":
                            delivered = True
                        elif result == "dead":
                            d.dead_at = datetime.utcnow()
                            s.add(d)
                            stats["dead"] += 1
                    if delivered:
                        s.add(PushLog(user_id=user_id, kind=cand["kind"], family=family, dedup_key=cand["key"],
                                      local_date=today))
                        stats["sent"] += 1
                if not delivered and email_ok:
                    await _email(s, user_id, cand, family, settings, today, stats, mail, address)
                s.commit()
                if tried >= open_families:
                    break
    logger.info(f"notice run: {stats}")
    return stats


async def _email(s: Session, user_id: str, cand: dict, family: str, settings: UserSettings, today: date, stats: dict,
                 mail: Optional[email_engine.Mailer], address: email_engine.AddressLookup) -> None:
    """The e-mail channel for one candidate. Never raises: a provider error is an email_log row."""
    lang = normalize_language(settings.language)
    try:
        to = None if email_engine.dry_run() else await address(user_id)
        if not email_engine.dry_run() and not to:
            stats.setdefault("no_address", 0)
            stats["no_address"] += 1
            return  # no known address: nothing to send, nothing to record
        status, detail = await email_engine.deliver(cand["kind"], lang, values_for(cand, lang),
                                                    cand["data"].get("route", "/dashboard"), to, mail)
    except Exception as e:
        status, detail = "error", f"engine: {type(e).__name__}"
    s.add(EmailLog(user_id=user_id, kind=cand["kind"], family=family, dedup_key=cand["key"], language=lang,
                   status=status, detail=detail, local_date=today))
    if status == "error":
        stats["email_errors"] += 1
        logger.warning(f"email: {cand['kind']} failed ({detail})")
    else:
        stats["emailed"] += 1


async def loop() -> None:
    """Every hour, a couple of minutes past the hour."""
    while True:
        now = datetime.now(timezone.utc)
        nxt = (now + timedelta(hours=1)).replace(minute=2, second=0, microsecond=0)
        await asyncio.sleep(max(60.0, (nxt - now).total_seconds()))
        try:
            await run_once()
        except Exception:
            logger.exception("notice run failed")

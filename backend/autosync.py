"""
Auto-sync Plaid — KoreX pulls each user's bank by itself at the 07:00 and 17:15 batches
(the user's local time), so the mission, the GPS and the calendar open with fresh inputs.
Misión 2026-12-17-autosync-plaid. This module only FEEDS inputs (balances, transactions, cuts,
subscription dates); the decisions stay in velocity_engine.

Off by default: AUTOSYNC_PLAID_ENABLED + PLAID_CLIENT_ID/PLAID_SECRET + PLAID_TOKEN_KEY (Fernet
key, encrypts the access tokens at rest). Without all of them nothing runs and /api/autosync/*
answers 404: the operator's sync (POST /api/sync/mark, "operador-ia") keeps working as today.

Per Item, in ONE database transaction (a failure rolls the Item back; the others go on):
  balances      /accounts/get — deposit accounts take `available` (house rule), debts `current`.
  transactions  /transactions/sync from the stored cursor, applied by plaid_transaction_id:
                added → inserted (classified by transaction_classifier); an operator row with the
                same account/date/amount and no Plaid id is adopted instead of duplicated;
                modified → updated; removed → DELETED (the app has no "deleted" state: every
                reader — mission, analytics, lists — sums the rows that exist, so a removed
                Plaid row must not exist). Pending transactions are skipped: Plaid sends them
                again, posted, under another id. Plaid amounts are positive for money out;
                KoreX stores the opposite sign. Balances come from Plaid, so a synced row never
                moves Account.balance (no double count).
  cuts          /liabilities/get — the last statement of each linked card → CutHistory through
                routers.cuts.upsert_cut (source "automatica"): balance, minimum and due date.
Per user, after the Items: subscriptions (reconcile_subscriptions) and SyncState
(routers.sync.record_sync, source "automatica", the real time the batch finished — only when at
least one Item synced). Every batch leaves a plaid_sync_runs row: counts, Plaid calls, errors.

Resilience: a Plaid error is retried with backoff (ATTEMPTS, BACKOFF) inside the same batch,
except the ones a retry cannot fix (NO_RETRY; login errors mark the Item `login_required`, a
re-login only the user can do). A batch interrupted by a restart is resumed (same row; the
cursor and plaid_transaction_id make the replay a no-op). No exception leaves run_once.
"""
import asyncio
import logging
import os
import time
from collections import Counter
from datetime import date, datetime, time as dtime, timedelta, timezone
from decimal import Decimal
from typing import Optional
from zoneinfo import ZoneInfo

from dateutil.relativedelta import relativedelta
from sqlalchemy.exc import IntegrityError
from sqlmodel import Session, select

import database
from auth import DEMO_USER_ID
from helpers import norm_name
from models import (Account, MovementLog, PlaidItem, PlaidSyncRun, PushDevice, RecurringSubscription,
                    Transaction, UserSettings)
from plaid_gateway import PlaidError, PlaidGateway, credentials_present
from transaction_classifier import classify_transaction

logger = logging.getLogger("korex.autosync")

DEFAULT_TZ = "America/Chicago"
WINDOWS = (("07:00", dtime(7, 0)), ("17:15", dtime(17, 15)))  # same batches as routers/sync.py
TICK_SECONDS = 300            # the loop looks every 5 minutes for batches that are due
LEASE = timedelta(minutes=15)  # a "running" batch younger than this belongs to someone else
ATTEMPTS = 3
BACKOFF = (2, 8)              # seconds before the 2nd and 3rd attempt
LOGIN_CODES = {"ITEM_LOGIN_REQUIRED", "PENDING_EXPIRATION", "PENDING_DISCONNECT", "USER_PERMISSION_REVOKED"}
NO_RETRY = LOGIN_CODES | {"INVALID_ACCESS_TOKEN", "ITEM_NOT_FOUND", "ACCESS_NOT_GRANTED", "INVALID_API_KEYS",
                          "INVALID_CREDENTIALS", "ITEM_LOCKED", "NO_ACCOUNTS", "TokenMissing"}
# Liabilities not offered for this Item: not an error, there are just no statements to read
NO_LIABILITIES = {"NO_LIABILITY_ACCOUNTS", "PRODUCTS_NOT_SUPPORTED", "INVALID_PRODUCT", "PRODUCT_NOT_READY",
                  "ADDITIONAL_CONSENT_REQUIRED"}

# Subscriptions (documented rule): a charge matches when its normalised name contains the
# subscription's (helpers.norm_name), it is money out of the subscription's account (any account
# if it has none), its amount is within ±max($1.00, 10%) and its date is at most EARLY_DAYS before
# the expected date. Missing past GRACE_DAYS[frequency] → «¿sigue viva?» (never cancelled).
EARLY_DAYS = 3
GRACE_DAYS = {"weekly": 3, "monthly": 7, "annual": 14}
AMOUNT_TOLERANCE_PCT = Decimal("0.10")
AMOUNT_TOLERANCE_MIN = Decimal("1.00")

COUNT_KEYS = ("balances", "tx_added", "tx_modified", "tx_removed", "tx_adopted", "tx_unmapped", "cuts",
              "subs_rolled", "subs_flagged", "items_ok", "items_error")


# ── Switch, encryption, gateway ─────────────────────────────────────────

def flag_on() -> bool:
    return os.getenv("AUTOSYNC_PLAID_ENABLED", "").strip().lower() in ("1", "true", "yes", "on")


def _fernet():
    from cryptography.fernet import Fernet
    key = os.getenv("PLAID_TOKEN_KEY", "").strip()
    if not key:
        return None
    try:
        return Fernet(key.encode())
    except (ValueError, TypeError):
        return None


def configured() -> bool:
    """All or nothing: flag + Plaid credentials + a valid encryption key."""
    return flag_on() and credentials_present() and _fernet() is not None


def encrypt_token(plain: str) -> str:
    f = _fernet()
    if f is None:
        raise RuntimeError("PLAID_TOKEN_KEY missing or invalid")
    return f.encrypt(plain.encode()).decode()


def decrypt_token(stored: str) -> str:
    f = _fernet()
    if f is None:
        raise RuntimeError("PLAID_TOKEN_KEY missing or invalid")
    return f.decrypt(stored.encode()).decode()


def get_gateway():
    """A fresh, stateless client per use (tests replace this)."""
    return PlaidGateway()


def _sleep(seconds: float) -> None:
    time.sleep(seconds)


# ── Batches ─────────────────────────────────────────────────────────────

def _zone(tz_name: Optional[str]):
    try:
        return ZoneInfo(tz_name or DEFAULT_TZ)
    except Exception:
        return ZoneInfo(DEFAULT_TZ)


def due_window(now: datetime, tz_name: Optional[str]) -> tuple:
    """The latest batch (local day, "07:00" | "17:15") whose time has already come for this zone."""
    local = now.astimezone(_zone(tz_name))
    for label, at in reversed(WINDOWS):
        if local.time() >= at:
            return local.date(), label
    return local.date() - timedelta(days=1), WINDOWS[-1][0]


def user_timezone(s: Session, user_id: str) -> str:
    settings = s.exec(select(UserSettings).where(UserSettings.user_id == user_id)).first()
    if settings and settings.timezone:
        return settings.timezone
    dev = s.exec(select(PushDevice).where(PushDevice.user_id == user_id, PushDevice.dead_at == None)  # noqa: E711
                 .order_by(PushDevice.last_seen_at.desc())).first()
    return dev.timezone if dev else DEFAULT_TZ


# ── One Item ────────────────────────────────────────────────────────────

def _fetch(gw, token: str, cursor: Optional[str], calls: Counter) -> dict:
    calls["accounts_get"] += 1
    accounts = gw.accounts(token)
    calls["liabilities_get"] += 1
    try:
        liabilities = gw.liabilities(token)
    except PlaidError as e:
        if e.code not in NO_LIABILITIES:
            raise
        liabilities = []
    added, modified, removed = [], [], []
    while True:
        calls["transactions_sync"] += 1
        try:
            page = gw.transactions_sync(token, cursor)
        except PlaidError as e:
            if e.code == "PRODUCT_NOT_READY":  # first pull still running at Plaid: next batch
                break
            raise
        added += page["added"]
        modified += page["modified"]
        removed += page["removed"]
        cursor = page["next_cursor"]
        if not page["has_more"]:
            break
    return {"accounts": accounts, "liabilities": liabilities, "added": added, "modified": modified,
            "removed": removed, "cursor": cursor}


def _category(acc: Account, amount: Decimal, t: dict) -> str:
    """Money INTO a debt account is a payment (the mission counts it since the cut); everything
    else takes the classifier's tag (income | debt | life | transfer), never 'payment'."""
    if acc.type == "debt" and amount > 0:
        return "payment"
    return classify_transaction(Decimal(str(t["amount"])), t.get("name") or "", t.get("merchant_name"),
                                t.get("category"))["tag"]


def _apply_tx(s: Session, user_id: str, by_plaid: dict, t: dict, counts: Counter, modified: bool) -> None:
    if t.get("pending"):
        return
    acc = by_plaid.get(t["account_id"])
    if acc is None:
        counts["tx_unmapped"] += 1
        return
    amount = -Decimal(str(t["amount"]))
    description = (t.get("merchant_name") or t.get("name") or "").strip() or "—"
    category = _category(acc, amount, t)
    row = s.exec(select(Transaction).where(Transaction.plaid_transaction_id == t["transaction_id"])).first()
    if row is not None and row.user_id != user_id:
        return  # Plaid ids are global; never touch another user's row
    if row is None:
        twin = s.exec(select(Transaction).where(
            Transaction.user_id == user_id, Transaction.account_id == acc.id, Transaction.date == t["date"],
            Transaction.amount == amount, Transaction.plaid_transaction_id == None)).first()  # noqa: E711
        if twin is not None:  # the operator already wrote it: adopt, don't duplicate
            twin.plaid_transaction_id = t["transaction_id"]
            s.add(twin)
            counts["tx_adopted"] += 1
            return
        s.add(Transaction(user_id=user_id, account_id=acc.id, date=t["date"], amount=amount,
                          description=description, category=category, plaid_transaction_id=t["transaction_id"]))
        counts["tx_added"] += 1
        return
    # Already stored. A replayed "added" only corrects the money facts; "modified" takes all of it.
    want = {"account_id": acc.id, "date": t["date"], "amount": amount}
    if modified:
        want.update(description=description, category=category)
    if any(getattr(row, k) != v for k, v in want.items()):
        for k, v in want.items():
            setattr(row, k, v)
        s.add(row)
        counts["tx_modified"] += 1


def _apply(s: Session, item: PlaidItem, data: dict, counts: Counter) -> None:
    from routers.cuts import upsert_cut
    user_id = item.user_id
    by_plaid = {a.plaid_account_id: a for a in s.exec(select(Account).where(
        Account.user_id == user_id, Account.plaid_account_id != None)).all()}  # noqa: E711

    for pa in data["accounts"]:
        acc = by_plaid.get(pa["account_id"])
        if acc is None:
            continue
        if acc.type == "debt":
            new = pa["current"]
            new = None if new is None else max(Decimal("0"), Decimal(str(new)))
        else:
            new = pa["available"] if pa["available"] is not None else pa["current"]  # house rule: available
        if new is None:
            continue
        new = Decimal(str(new))
        if Decimal(str(acc.balance)) != new:
            acc.balance = new
            s.add(acc)
            counts["balances"] += 1

    for t in data["added"]:
        _apply_tx(s, user_id, by_plaid, t, counts, modified=False)
    for t in data["modified"]:
        _apply_tx(s, user_id, by_plaid, t, counts, modified=True)
    for r in data["removed"]:
        row = s.exec(select(Transaction).where(Transaction.user_id == user_id,
                                               Transaction.plaid_transaction_id == r["transaction_id"])).first()
        if row is None:
            continue
        for log in s.exec(select(MovementLog).where(MovementLog.verified_transaction_id == row.id)).all():
            log.verified_transaction_id = None
            s.add(log)
        s.flush()
        s.delete(row)
        counts["tx_removed"] += 1

    for li in data["liabilities"]:
        acc = by_plaid.get(li["account_id"])
        if acc is None or acc.type != "debt":
            continue
        issued, stmt = li.get("last_statement_issue_date"), li.get("last_statement_balance")
        if issued is None or stmt is None:
            continue
        _, _, changed = upsert_cut(s, user_id, acc, issued, max(Decimal("0"), Decimal(str(stmt))), "automatica",
                                   li.get("minimum_payment_amount"), li.get("next_payment_due_date"), commit=False)
        counts["cuts"] += int(changed)

    item.cursor = data["cursor"]
    item.accounts_snapshot = [{"plaid_account_id": a["account_id"], "name": a.get("name"), "mask": a.get("mask"),
                               "type": a.get("type"), "subtype": a.get("subtype")} for a in data["accounts"]]
    item.status, item.last_error = "active", None
    item.last_synced_at = item.updated_at = datetime.utcnow()
    s.add(item)


def sync_item(item_pk: int, gw) -> dict:
    """Fetch (with retries) and apply one Item in its own transaction. Never raises."""
    calls: Counter = Counter()
    counts: Counter = Counter()
    attempts, code = 0, None
    with Session(database.engine) as s:
        item = s.get(PlaidItem, item_pk)
        try:
            token = decrypt_token(item.access_token_enc)
        except Exception:
            token, code = None, "TokenMissing"
        while token is not None:
            attempts += 1
            try:
                data = _fetch(gw, token, item.cursor, calls)
                _apply(s, item, data, counts)
                s.commit()
                return {"ok": True, "counts": counts, "calls": calls, "attempts": attempts}
            except PlaidError as e:
                s.rollback()
                code = e.code
            except Exception as e:  # a bug or a network error: same treatment, the Item is rolled back
                s.rollback()
                code = type(e).__name__[:64]
            if code in NO_RETRY or attempts >= ATTEMPTS:
                break
            _sleep(BACKOFF[min(attempts, len(BACKOFF)) - 1])
        del token
        item = s.get(PlaidItem, item_pk)
        item.status = "login_required" if code in LOGIN_CODES else "error"
        item.last_error, item.updated_at = code, datetime.utcnow()
        s.add(item)
        s.commit()
    logger.warning(f"autosync: item {item_pk} failed ({code}, {attempts} attempt(s))")
    return {"ok": False, "counts": counts, "calls": calls, "attempts": attempts, "code": code}


# ── Subscriptions ───────────────────────────────────────────────────────

def _roll(d: date, frequency: str) -> date:
    if frequency == "weekly":
        return d + timedelta(days=7)
    if frequency == "annual":
        return d + relativedelta(years=1)
    return d + relativedelta(months=1)


def _same_service(sub_name: str, description: str) -> bool:
    a, b = norm_name(sub_name), norm_name(description)
    return bool(a) and len(b) >= 3 and (a in b or b in a)


def _amount_ok(expected: Decimal, charged: Decimal) -> bool:
    return abs(charged - expected) <= max(AMOUNT_TOLERANCE_MIN, expected * AMOUNT_TOLERANCE_PCT)


def reconcile_subscriptions(s: Session, user_id: str, today: date, counts: Counter) -> None:
    """Roll next_charge_date of each ACTIVE dated subscription whose charge reached the bank; mark
    «¿sigue viva?» (alive_check_at) when the expected charge is late past its grace. Only for
    subscriptions whose money can be seen: its account is linked to Plaid (or it has no account
    and the user has at least one linked account). Never cancels nor deletes."""
    linked = {a.id for a in s.exec(select(Account).where(Account.user_id == user_id,
                                                         Account.plaid_account_id != None)).all()}  # noqa: E711
    if not linked:
        return
    subs = [x for x in s.exec(select(RecurringSubscription).where(
        RecurringSubscription.user_id == user_id, RecurringSubscription.status == "active",
        RecurringSubscription.next_charge_date != None)).all()]  # noqa: E711
    if not subs:
        return
    oldest = min(date.fromisoformat(x.next_charge_date[:10]) for x in subs) - timedelta(days=EARLY_DAYS)
    charges = sorted(s.exec(select(Transaction).where(
        Transaction.user_id == user_id, Transaction.amount < 0, Transaction.date >= oldest.isoformat(),
        Transaction.date <= today.isoformat())).all(), key=lambda t: (t.date, t.id or 0))
    for sub in subs:
        if sub.account_id is not None and sub.account_id not in linked:
            continue
        expected = date.fromisoformat(sub.next_charge_date[:10])
        last = sub.last_charge_date
        amount = Decimal(str(sub.amount))
        rolled = False
        for _ in range(60):  # bounded: at most five years of weekly catch-up
            lo = (expected - timedelta(days=EARLY_DAYS)).isoformat()
            hit = next((t for t in charges
                        if t.date >= lo and (last is None or t.date > last)
                        and (sub.account_id is None or t.account_id == sub.account_id)
                        and _same_service(sub.name, t.description)
                        and _amount_ok(amount, abs(Decimal(str(t.amount))))), None)
            if hit is None:
                break
            paid_on = date.fromisoformat(hit.date)
            while _roll(expected, sub.frequency) - timedelta(days=EARLY_DAYS) <= paid_on:
                expected = _roll(expected, sub.frequency)  # missed periods: the charge pays the latest
            expected = _roll(expected, sub.frequency)
            last, rolled = hit.date, True
        if rolled:
            sub.next_charge_date, sub.last_charge_date, sub.alive_check_at = expected.isoformat(), last, None
            s.add(sub)
            counts["subs_rolled"] += 1
        elif today > expected + timedelta(days=GRACE_DAYS.get(sub.frequency, 7)) and sub.alive_check_at is None:
            sub.alive_check_at = today.isoformat()
            s.add(sub)
            counts["subs_flagged"] += 1


# ── One user, one batch ─────────────────────────────────────────────────

def _run_dict(run: PlaidSyncRun) -> dict:
    return {"id": run.id, "local_date": run.local_date.isoformat(), "tanda": run.tanda, "status": run.status,
            "started_at": run.started_at.replace(tzinfo=timezone.utc).isoformat() if run.started_at else None,
            "finished_at": run.finished_at.replace(tzinfo=timezone.utc).isoformat() if run.finished_at else None,
            "counts": run.counts or {}, "errors": run.errors or []}


def _claim(s: Session, user_id: str, tanda: str, local_date: date) -> PlaidSyncRun:
    q = select(PlaidSyncRun).where(PlaidSyncRun.user_id == user_id, PlaidSyncRun.local_date == local_date,
                                   PlaidSyncRun.tanda == tanda)
    run = s.exec(q).first()
    if run is None:
        try:
            run = PlaidSyncRun(user_id=user_id, local_date=local_date, tanda=tanda)
            s.add(run)
            s.commit()
        except IntegrityError:  # another worker created it first
            s.rollback()
            run = s.exec(q).one()
    return run


def run_user(user_id: str, tanda: str, local_date: date, gw=None, now: Optional[datetime] = None,
             force: bool = False) -> dict:
    """Sync every Item of one user for one batch. A finished batch is not run again unless forced."""
    gw = gw or get_gateway()
    with Session(database.engine) as s:
        run = _claim(s, user_id, tanda, local_date)
        if run.status != "running" and not force:
            return _run_dict(run)
        run.status, run.started_at, run.finished_at = "running", datetime.utcnow(), None
        s.add(run)
        s.commit()
        item_ids = [i.id for i in s.exec(select(PlaidItem).where(PlaidItem.user_id == user_id,
                                                                 PlaidItem.status != "revoked")
                                         .order_by(PlaidItem.id)).all()]
        run_pk = run.id

    counts: Counter = Counter()
    calls: Counter = Counter()
    errors = []
    for pk in item_ids:
        res = sync_item(pk, gw)
        calls.update(res["calls"])
        if res["ok"]:
            counts.update(res["counts"])
            counts["items_ok"] += 1
        else:
            counts["items_error"] += 1
            errors.append({"item": pk, "code": res["code"], "attempts": res["attempts"]})

    with Session(database.engine) as s:
        if counts["items_ok"]:
            try:
                reconcile_subscriptions(s, user_id, local_date, counts)
                s.commit()
            except Exception as e:
                s.rollback()
                errors.append({"item": None, "code": f"subscriptions:{type(e).__name__}"[:64], "attempts": 1})
            from routers.sync import record_sync
            record_sync(s, user_id, "automatica")  # the real time this batch finished
        run = s.get(PlaidSyncRun, run_pk)
        run.counts = {**{k: counts[k] for k in COUNT_KEYS}, "api_calls": dict(calls)}
        run.errors = errors
        run.status = "ok" if not errors else ("partial" if counts["items_ok"] else "error")
        run.finished_at = datetime.utcnow()
        s.add(run)
        s.commit()
        s.refresh(run)
        out = _run_dict(run)
    logger.info(f"autosync: batch {tanda} {local_date} → {out['status']} {out['counts']}")
    return out


# ── Every user ──────────────────────────────────────────────────────────

def run_once(now: Optional[datetime] = None, gw=None) -> dict:
    """One look at every user with a linked bank: run the batch that is due and not yet done."""
    if not configured():
        return {"skipped": "not configured"}
    now = (now or datetime.now(timezone.utc)).astimezone(timezone.utc)
    stats = {"users": 0, "ran": 0, "failed": 0}
    with Session(database.engine) as s:
        users = sorted({u for u in s.exec(select(PlaidItem.user_id).where(PlaidItem.status != "revoked")).all()
                        if u != DEMO_USER_ID})
    gw = gw or get_gateway()
    for user_id in users:
        stats["users"] += 1
        try:
            with Session(database.engine) as s:
                local_date, tanda = due_window(now, user_timezone(s, user_id))
                run = s.exec(select(PlaidSyncRun).where(PlaidSyncRun.user_id == user_id,
                                                        PlaidSyncRun.local_date == local_date,
                                                        PlaidSyncRun.tanda == tanda)).first()
                if run is not None and (run.status != "running" or run.started_at > now.replace(tzinfo=None) - LEASE):
                    continue  # done, or another process is on it
            run_user(user_id, tanda, local_date, gw=gw, now=now)
            stats["ran"] += 1
        except Exception:
            stats["failed"] += 1
            logger.exception("autosync: user batch failed")
    return stats


async def loop() -> None:
    """Started by main.py only when configured(). Looks every TICK_SECONDS; the DB and Plaid
    work runs in a thread so the event loop keeps serving requests."""
    while True:
        try:
            await asyncio.to_thread(run_once)
        except Exception:
            logger.exception("autosync run failed")
        await asyncio.sleep(TICK_SECONDS)

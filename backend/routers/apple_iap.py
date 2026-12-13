"""
KoreX — Apple In-App Purchase (iOS build sold through the App Store), via RevenueCat.

Decision 2026-12-12: the iOS app NEVER opens the web (Stripe) checkout — Apple charges.
The client buys with StoreKit through the RevenueCat SDK (@revenuecat/purchases-capacitor,
appUserID = the KoreX user id). RevenueCat validates the receipt with Apple and ingests
App Store Server Notifications; this router is how any of that reaches OUR database.
The client never grants the plan — same rule as routers/google_play.py:

  POST /verify   the app, after a purchase or a restore: this server reads the subscriber
                 from the RevenueCat REST API (GET /v1/subscribers/{user_id}) and only then
                 writes the SAME Subscription row Stripe/Play write (plan `freedom`,
                 store_source `apple`). The subscriber id IS the authenticated user id, so a
                 token can't be replayed into another account.
  POST /webhook  RevenueCat events (renewals, cancellations, expirations, billing issues)
                 keep the row current, gated by a shared-secret Authorization header.

Config is read at request time; without it every endpoint answers 503 (fail closed), like
the Stripe and Play routers. Secrets come from env vars only (Railway) and are never logged.
  REVENUECAT_SECRET_KEY    secret API key (sk_…) for the REST API
  REVENUECAT_WEBHOOK_AUTH  exact Authorization header value RevenueCat is configured to send
"""
import logging
import os
from datetime import datetime, timezone
from typing import Optional
from urllib.parse import quote

import httpx
from fastapi import APIRouter, Depends, HTTPException, Request
from fastapi.responses import JSONResponse
from sqlmodel import Session, select

from auth import get_current_user_id
from database import get_session
from rate_limit import limiter
from models import Subscription
from plan_guard import _parse_ts

logger = logging.getLogger("korex.apple_iap")
router = APIRouter(prefix="/api/subscriptions/apple", tags=["subscriptions"])

PAID_PLAN = "freedom"  # the one plan sold, same key Stripe and Play grant
STORE = "apple"
RC_API_BASE = "https://api.revenuecat.com/v1"

# Auto-renewable annual subscription to create in App Store Connect (trial: 7 days via an
# introductory offer). Keep in sync with frontend lib/appleBilling APPLE_PRODUCT_ID.
APPLE_PRODUCT_ID = "com.korexf.app.anual"


def _secret_key() -> str:
    return os.getenv("REVENUECAT_SECRET_KEY", "").strip()


def _webhook_auth() -> str:
    return os.getenv("REVENUECAT_WEBHOOK_AUTH", "").strip()


# ── RevenueCat REST API (the only network call; tests replace this) ─────────────────

async def fetch_subscriber(user_id: str) -> Optional[dict]:
    """GET /v1/subscribers/{app_user_id}. None = RevenueCat doesn't know this user yet.
    NOTE: on an unknown id RevenueCat creates and returns an empty subscriber (200), so the
    'no purchase' answer is an empty subscriptions map, not a 404."""
    url = f"{RC_API_BASE}/subscribers/{quote(user_id, safe='')}"
    headers = {"Authorization": f"Bearer {_secret_key()}"}
    try:
        async with httpx.AsyncClient() as client:
            resp = await client.get(url, headers=headers, timeout=15.0)
    except httpx.HTTPError:
        raise HTTPException(status_code=502, detail="The subscription service is unreachable. Try again.")
    if resp.status_code == 404:
        return None
    if resp.status_code != 200:
        logger.error(f"RevenueCat subscribers.get failed: {resp.status_code}")
        raise HTTPException(status_code=502, detail="The subscription service is unreachable. Try again.")
    return resp.json()


# ── Reading a RevenueCat subscriber ──────────────────────────────────────────────────

def _subscription_state(sub: dict, now: Optional[datetime] = None) -> tuple[bool, str, Optional[str]]:
    """(grants access?, status for the row, period end ISO). Same vocabulary as the Stripe
    and Play rows: on_trial / active / past_due (grace) / cancelled (paid until period end)
    / expired. plan_guard.PAID_ACCESS_STATUSES decides access from it unchanged."""
    now = now or datetime.now(timezone.utc)
    if sub.get("refunded_at"):
        return False, "expired", sub.get("expires_date")
    expires = sub.get("expires_date")
    expires_dt = _parse_ts(expires)
    if expires_dt and expires_dt > now:
        if sub.get("unsubscribe_detected_at"):  # auto-renew off: still paid until expires_date
            return True, "cancelled", expires
        if (sub.get("period_type") or "").lower() == "trial":
            return True, "on_trial", expires
        return True, "active", expires
    grace = _parse_ts(sub.get("grace_period_expires_date"))
    if grace and grace > now:  # billing issue, Apple still retrying: access stays on
        return True, "past_due", sub.get("grace_period_expires_date")
    return False, "expired", expires


def _write(session: Session, user_id: str, plan: str, status: str, period_end: Optional[str], updated_at: str):
    """The Apple twin of google_play._write: same row, same plan key. Stripe's own fields
    (ls_*, portal urls) and Play's (gp_purchase_token) are left as they are."""
    row = session.exec(select(Subscription).where(Subscription.user_id == user_id)).first()
    if row is None:
        row = Subscription(user_id=user_id, created_at=updated_at)
    row.plan, row.status = plan, status
    row.current_period_end = period_end or row.current_period_end
    row.store_source = STORE
    row.updated_at = updated_at
    session.add(row)
    session.commit()


def _now_iso() -> str:
    return datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%S.%f")[:-3] + "Z"


def _ms_to_iso(ms) -> Optional[str]:
    try:
        return datetime.fromtimestamp(int(ms) / 1000, tz=timezone.utc).strftime("%Y-%m-%dT%H:%M:%S.%f")[:-3] + "Z"
    except (TypeError, ValueError):
        return None


# ── Verify (the app, after a purchase or a restore) ─────────────────────────────────

@router.post("/verify")
async def verify_purchase(user_id: str = Depends(get_current_user_id),
                          session: Session = Depends(get_session)):
    if not _secret_key():
        raise HTTPException(status_code=503, detail="Apple billing isn't available yet.")

    data = await fetch_subscriber(user_id)
    subs = ((data or {}).get("subscriber") or {}).get("subscriptions") or {}
    sub = subs.get(APPLE_PRODUCT_ID)
    # Only what the App Store charges counts here: a Stripe/Play purchase has its own router
    if not sub or (sub.get("store") or "").lower() != "app_store":
        return {"granted": False, "status": "none", "plan": None, "current_period_end": None,
                "store_source": STORE}

    grants, status, period_end = _subscription_state(sub)
    if not grants:  # explicit answer, nothing written: an expired purchase never downgrades a row
        return {"granted": False, "status": status, "plan": None, "current_period_end": period_end,
                "store_source": STORE}

    _write(session, user_id, PAID_PLAN, status, period_end, _now_iso())
    logger.info(f"Apple subscription verified: user={user_id} status={status}")
    return {"granted": True, "status": status, "plan": PAID_PLAN, "current_period_end": period_end,
            "store_source": STORE}


# ── Webhook (RevenueCat events) ─────────────────────────────────────────────────────

# type → (grants access?, row status); period_type TRIAL refines the granting ones below
_GRANTING_EVENTS = {"INITIAL_PURCHASE", "RENEWAL", "UNCANCELLATION", "PRODUCT_CHANGE"}


def _event_state(event: dict) -> Optional[tuple[bool, str]]:
    """None = event type we don't act on. Mirrors google_play's RTDN vocabulary."""
    etype = event.get("type", "")
    if etype in _GRANTING_EVENTS:
        trial = (event.get("period_type") or "").upper() == "TRIAL"
        return True, ("on_trial" if trial else "active")
    if etype == "CANCELLATION":
        # Auto-renew off or a refund. A refund (CUSTOMER_SUPPORT) ends access now; a plain
        # unsubscribe stays paid until expiration_at_ms (plan_guard drops it at period end).
        if (event.get("cancel_reason") or "") == "CUSTOMER_SUPPORT":
            return False, "expired"
        return True, "cancelled"
    if etype == "EXPIRATION":
        return False, "expired"
    if etype == "BILLING_ISSUE":
        return True, "past_due"  # grace period: Apple is still retrying the charge
    if etype == "SUBSCRIPTION_PAUSED":
        return False, "paused"
    return None


@router.post("/webhook")
@limiter.exempt  # RevenueCat delivers in bursts; the Authorization header is the gate
async def handle_webhook(request: Request, session: Session = Depends(get_session)):
    expected = _webhook_auth()
    if not expected:  # fail closed; RevenueCat retries non-2xx deliveries, nothing is lost
        logger.error("REVENUECAT_WEBHOOK_AUTH is not set — rejecting webhook")
        return JSONResponse(status_code=503, content={"error": "Webhook not configured"})
    if request.headers.get("Authorization", "") != expected:
        logger.warning("RevenueCat webhook Authorization mismatch")
        return JSONResponse(status_code=401, content={"error": "Invalid authorization"})

    try:
        event = (await request.json()).get("event") or {}
    except Exception:
        return JSONResponse(status_code=400, content={"error": "Invalid JSON"})

    etype = event.get("type", "")
    if etype == "TEST":
        return JSONResponse(status_code=200, content={"ok": True, "result": "test"})

    if etype == "TRANSFER":
        # The purchase moved to another RevenueCat app user (restore on a second account):
        # the old account stops being the one Apple charges. The new one gets granted by its
        # own verify / INITIAL_PURCHASE path, never here.
        result = "ignored"
        for old_uid in event.get("transferred_from") or []:
            row = session.exec(select(Subscription).where(Subscription.user_id == old_uid)).first()
            if row is not None and row.store_source == STORE:
                row.plan, row.status = "starter", "expired"
                row.updated_at = _ms_to_iso(event.get("event_timestamp_ms")) or _now_iso()
                session.add(row)
                session.commit()
                result = "transferred"
        return JSONResponse(status_code=200, content={"ok": True, "result": result})

    if (event.get("store") or "").upper() != "APP_STORE":
        return JSONResponse(status_code=200, content={"ok": True, "ignored": "other store"})
    if event.get("product_id") != APPLE_PRODUCT_ID:
        return JSONResponse(status_code=200, content={"ok": True, "ignored": "other product"})

    state = _event_state(event)
    if state is None:
        logger.info(f"Unhandled RevenueCat event: {etype}")
        return JSONResponse(status_code=200, content={"ok": True, "result": "ignored"})
    grants, status = state

    user_id = event.get("app_user_id") or ""
    if not user_id or user_id.startswith("$RCAnonymousID:"):  # we always logIn, but fail safe
        return JSONResponse(status_code=200, content={"ok": True, "warning": "no user"})

    row = session.exec(select(Subscription).where(Subscription.user_id == user_id)).first()
    event_at = _ms_to_iso(event.get("event_timestamp_ms"))

    # Ordering + idempotency (same rule as the Stripe webhook and Play RTDN):
    # nothing older than what we stored
    if row is not None and event_at and _parse_ts(row.updated_at) and _parse_ts(event_at) <= _parse_ts(row.updated_at):
        logger.info(f"Stale/duplicate RevenueCat event ignored: {etype}")
        return JSONResponse(status_code=200, content={"ok": True, "duplicate": True})

    # A non-granting Apple event never touches a row another store charges now
    if not grants and row is not None and row.store_source != STORE:
        return JSONResponse(status_code=200, content={"ok": True, "ignored": "row charged by another store"})

    period_end = _ms_to_iso(event.get("expiration_at_ms"))
    plan = PAID_PLAN if status in ("on_trial", "active", "past_due", "cancelled") else "starter"
    _write(session, user_id, plan, status, period_end, event_at or _now_iso())
    logger.info(f"RevenueCat {etype}: user={user_id} plan={plan} status={status}")
    return JSONResponse(status_code=200, content={"ok": True})

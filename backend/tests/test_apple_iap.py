"""Apple IAP (iOS build, via RevenueCat): the plan is granted ONLY after the server reads
the subscriber from RevenueCat (REST API mocked here), with the same row/plan Stripe and
Play write. The webhook keeps it current and never degrades on old or duplicate events.
No config = 503 / fail closed."""
import json
from datetime import datetime, timedelta, timezone

import pytest
from sqlmodel import Session, select

import database
from auth import get_current_user_id
from main import app
from models import Subscription
from plan_guard import entitlement
from routers import apple_iap as ai

USER = "55555555-5555-4555-a555-555555555555"
OTHER = "66666666-6666-4666-a666-666666666666"
AUTH = "Bearer rc-webhook-secret"


def iso(days=300):
    return (datetime.now(timezone.utc) + timedelta(days=days)).strftime("%Y-%m-%dT%H:%M:%SZ")


def subscriber(expires=None, period_type="normal", store="app_store", unsubscribe=None,
               refunded=None, grace=None, product=ai.APPLE_PRODUCT_ID):
    return {"subscriber": {"subscriptions": {product: {
        "expires_date": expires or iso(), "period_type": period_type, "store": store,
        "unsubscribe_detected_at": unsubscribe, "refunded_at": refunded,
        "grace_period_expires_date": grace,
    }}}}


class RevenueCat:
    def __init__(self):
        self.subscribers = {}

    async def fetch(self, user_id):
        return self.subscribers.get(user_id, {"subscriber": {"subscriptions": {}}})


@pytest.fixture
def rc(monkeypatch):
    r = RevenueCat()
    monkeypatch.setenv("REVENUECAT_SECRET_KEY", "sk_test_unused")
    monkeypatch.setenv("REVENUECAT_WEBHOOK_AUTH", AUTH)
    monkeypatch.setattr(ai, "fetch_subscriber", r.fetch)
    app.dependency_overrides[get_current_user_id] = lambda: USER
    yield r
    app.dependency_overrides.pop(get_current_user_id, None)
    with Session(database.engine) as s:
        for row in s.exec(select(Subscription)).all():
            s.delete(row)
        s.commit()


def verify(client):
    return client.post("/api/subscriptions/apple/verify")


def event(client, etype, user=USER, auth=AUTH, **extra):
    body = {"event": {"type": etype, "app_user_id": user, "store": "APP_STORE",
                      "product_id": ai.APPLE_PRODUCT_ID,
                      "event_timestamp_ms": int(datetime.now(timezone.utc).timestamp() * 1000),
                      "expiration_at_ms": int((datetime.now(timezone.utc) + timedelta(days=300)).timestamp() * 1000),
                      **extra}}
    headers = {"Authorization": auth} if auth else {}
    return client.post("/api/subscriptions/apple/webhook", json=body, headers=headers)


def row(uid=USER):
    with Session(database.engine) as s:
        return s.exec(select(Subscription).where(Subscription.user_id == uid)).first()


def plan_of(uid=USER):
    with Session(database.engine) as s:
        return entitlement(s, uid)["plan"]


# ── Verify ───────────────────────────────────────────────────────────────────────────

def test_active_purchase_grants_freedom_on_the_same_row(client, rc):
    rc.subscribers[USER] = subscriber()
    r = verify(client)
    assert r.status_code == 200
    assert r.json()["granted"] is True and r.json()["plan"] == "freedom"
    assert r.json()["store_source"] == "apple"
    assert row().plan == "freedom" and row().status == "active" and row().store_source == "apple"
    assert plan_of() == "freedom"


def test_trial_grants_on_trial_and_cancelled_with_time_left_still_grants(client, rc):
    rc.subscribers[USER] = subscriber(period_type="trial")
    assert verify(client).json()["status"] == "on_trial"
    rc.subscribers[USER] = subscriber(unsubscribe=iso(-1))
    assert verify(client).json() | {"granted": True, "status": "cancelled"} == verify(client).json()
    assert plan_of() == "freedom"


def test_expired_or_refunded_answers_200_without_granting(client, rc):
    rc.subscribers[USER] = subscriber(expires=iso(-1))
    r = verify(client)
    assert r.status_code == 200 and r.json()["granted"] is False and r.json()["status"] == "expired"
    assert row() is None  # nothing written: an expired purchase never downgrades a row
    rc.subscribers[USER] = subscriber(refunded=iso(0))
    assert verify(client).json()["granted"] is False
    assert plan_of() == "starter"


def test_no_purchase_or_another_store_never_grants(client, rc):
    r = verify(client)  # RevenueCat knows nothing about this user
    assert r.status_code == 200 and r.json() == {
        "granted": False, "status": "none", "plan": None, "current_period_end": None, "store_source": "apple"}
    rc.subscribers[USER] = subscriber(store="play_store")
    assert verify(client).json()["granted"] is False


def test_billing_grace_period_grants_past_due(client, rc):
    rc.subscribers[USER] = subscriber(expires=iso(-1), grace=iso(10))
    r = verify(client)
    assert r.json()["granted"] is True and r.json()["status"] == "past_due"
    assert plan_of() == "freedom"


def test_without_config_everything_is_503(client, rc, monkeypatch):
    monkeypatch.delenv("REVENUECAT_SECRET_KEY")
    assert verify(client).status_code == 503
    monkeypatch.delenv("REVENUECAT_WEBHOOK_AUTH")
    assert event(client, "INITIAL_PURCHASE").status_code == 503


# ── Webhook ──────────────────────────────────────────────────────────────────────────

def test_webhook_rejects_a_bad_authorization(client, rc):
    assert event(client, "INITIAL_PURCHASE", auth="Bearer wrong").status_code == 401
    assert event(client, "INITIAL_PURCHASE", auth=None).status_code == 401
    assert row() is None


def test_webhook_lifecycle_purchase_cancel_expire(client, rc):
    ts = int(datetime.now(timezone.utc).timestamp() * 1000)
    assert event(client, "INITIAL_PURCHASE", period_type="TRIAL", event_timestamp_ms=ts).status_code == 200
    assert row().status == "on_trial" and plan_of() == "freedom"
    assert event(client, "RENEWAL", event_timestamp_ms=ts + 1000).status_code == 200
    assert row().status == "active"
    assert event(client, "CANCELLATION", cancel_reason="UNSUBSCRIBE", event_timestamp_ms=ts + 2000).status_code == 200
    assert row().status == "cancelled" and plan_of() == "freedom"  # paid until period end
    assert event(client, "UNCANCELLATION", event_timestamp_ms=ts + 3000).status_code == 200
    assert row().status == "active"
    assert event(client, "BILLING_ISSUE", event_timestamp_ms=ts + 4000).status_code == 200
    assert row().status == "past_due" and plan_of() == "freedom"
    assert event(client, "EXPIRATION", event_timestamp_ms=ts + 5000).status_code == 200
    assert row().plan == "starter" and row().status == "expired" and plan_of() == "starter"


def test_webhook_refund_ends_access_now(client, rc):
    ts = int(datetime.now(timezone.utc).timestamp() * 1000)
    event(client, "INITIAL_PURCHASE", event_timestamp_ms=ts)
    event(client, "CANCELLATION", cancel_reason="CUSTOMER_SUPPORT", event_timestamp_ms=ts + 1000)
    assert row().plan == "starter" and row().status == "expired"


def test_webhook_old_or_duplicate_event_never_degrades(client, rc):
    ts = int(datetime.now(timezone.utc).timestamp() * 1000)
    event(client, "INITIAL_PURCHASE", event_timestamp_ms=ts)
    r = event(client, "EXPIRATION", event_timestamp_ms=ts - 60000)  # out of order: older than the row
    assert r.status_code == 200 and r.json()["duplicate"] is True
    assert row().plan == "freedom"


def test_webhook_never_touches_a_row_charged_by_another_store(client, rc):
    with Session(database.engine) as s:
        s.add(Subscription(user_id=USER, plan="freedom", status="active", store_source="stripe",
                           updated_at="2020-01-01T00:00:00Z"))
        s.commit()
    assert event(client, "EXPIRATION").status_code == 200
    assert row().plan == "freedom" and row().store_source == "stripe"


def test_webhook_ignores_test_other_stores_and_other_products(client, rc):
    assert event(client, "TEST").json()["result"] == "test"
    assert event(client, "INITIAL_PURCHASE", store="PLAY_STORE").json()["ignored"] == "other store"
    assert event(client, "INITIAL_PURCHASE", product_id="otra.cosa").json()["ignored"] == "other product"
    assert row() is None


def test_webhook_transfer_expires_the_old_accounts_apple_row_only(client, rc):
    ts = int(datetime.now(timezone.utc).timestamp() * 1000)
    event(client, "INITIAL_PURCHASE", user=OTHER, event_timestamp_ms=ts)
    assert row(OTHER).plan == "freedom"
    body = {"event": {"type": "TRANSFER", "store": "APP_STORE", "event_timestamp_ms": ts + 1000,
                      "transferred_from": [OTHER], "transferred_to": [USER]}}
    r = client.post("/api/subscriptions/apple/webhook", json=body, headers={"Authorization": AUTH})
    assert r.status_code == 200 and r.json()["result"] == "transferred"
    assert row(OTHER).plan == "starter" and row(OTHER).status == "expired"
    assert row(USER) is None  # the new account is granted by its own verify, never here

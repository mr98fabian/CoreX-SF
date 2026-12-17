"""Fase 5: personal API tokens — hashing, isolation between users, scopes,
revocation, audit of writes, rate limit and default-deny."""
from decimal import Decimal

import pytest
from sqlmodel import Session, select

import api_tokens
import database
from auth import get_current_user_id, get_session_claims, DEMO_USER_ID
from main import app
from models import Account, ApiToken, ApiTokenAudit, Subscription, Transaction

A = "aaaaaaaa-aaaa-4aaa-aaaa-aaaaaaaaaaaa"
B = "bbbbbbbb-bbbb-4bbb-abbb-bbbbbbbbbbbb"
ALL = list(api_tokens.SCOPES)


@pytest.fixture(autouse=True)
def clean():
    api_tokens._hits.clear()
    yield
    app.dependency_overrides.pop(get_current_user_id, None)
    app.dependency_overrides.pop(get_session_claims, None)
    with Session(database.engine) as s:
        for model in (ApiTokenAudit, ApiToken, Transaction, Account, Subscription):
            for row in s.exec(select(model).where(model.user_id.in_([A, B]))).all():
                s.delete(row)
        s.commit()


def fresh_session(user):
    """Claims of a session that signed in just now (passes the M4 step-up with no password)."""
    import time
    return {"sub": user, "amr": [{"method": "password", "timestamp": int(time.time())}]}


def login(user):
    app.dependency_overrides[get_current_user_id] = lambda: user
    app.dependency_overrides[get_session_claims] = lambda: fresh_session(user)


def set_plan(user, plan="velocity", status="active"):
    """AI tokens are a paid feature (Fase 6 addendum 2)."""
    with Session(database.engine) as s:
        sub = s.exec(select(Subscription).where(Subscription.user_id == user)).first() or Subscription(user_id=user)
        sub.plan, sub.status = plan, status
        s.add(sub); s.commit()


def make_token(client, user, scopes=ALL, name="agent"):
    set_plan(user)
    login(user)
    r = client.post("/api/tokens", json={"name": name, "scopes": scopes})
    assert r.status_code == 200, r.text
    app.dependency_overrides.pop(get_current_user_id, None)
    return r.json()


def bearer(tok):
    return {"Authorization": f"Bearer {tok['token']}"}


def add_account(user, name, balance="1000.00"):
    with Session(database.engine) as s:
        acc = Account(user_id=user, name=name, type="debt", balance=Decimal(balance),
                      interest_rate=Decimal("20"), min_payment=Decimal("50"))
        s.add(acc); s.commit(); s.refresh(acc)
        return acc.id


# ── Storage ──────────────────────────────────────────────────

def test_plain_token_shown_once_and_only_hash_stored(client):
    tok = make_token(client, A)
    assert tok["token"].startswith("kx_") and len(tok["token"]) > 40
    with Session(database.engine) as s:
        row = s.get(ApiToken, tok["id"])
        assert row.token_hash == api_tokens.hash_token(tok["token"])
        assert tok["token"] not in str(row.model_dump())
    login(A)
    listed = client.get("/api/tokens").json()
    assert listed and all("token" not in t for t in listed)


# ── Isolation ────────────────────────────────────────────────

def test_token_only_sees_its_owner_accounts(client):
    add_account(A, "A card"); add_account(B, "B card")
    names = [a["name"] for a in client.get("/api/accounts", headers=bearer(make_token(client, A))).json()]
    assert names == ["A card"]


def test_token_cannot_write_to_another_users_account(client):
    b_acc = add_account(B, "B card", "1000.00")
    tok = make_token(client, A)
    r = client.post("/api/transactions/manual", headers=bearer(tok),
                    json={"account_id": b_acc, "amount": 100, "description": "x", "category": "payment", "date": "2026-11-03"})
    assert r.status_code == 404
    with Session(database.engine) as s:
        assert s.get(Account, b_acc).balance == Decimal("1000.00")


def test_created_account_belongs_to_token_owner_even_if_body_says_otherwise(client):
    tok = make_token(client, A)
    r = client.post("/api/accounts", headers=bearer(tok),
                    json={"name": "New", "type": "debt", "balance": 500, "interest_rate": 10, "user_id": B})
    assert r.status_code == 200 and r.json()["user_id"] == A


# ── Scopes / default deny / revocation ───────────────────────

def test_missing_scope_is_403(client):
    tok = make_token(client, A, scopes=["read:accounts"])
    assert client.get("/api/accounts", headers=bearer(tok)).status_code == 200
    assert client.get("/api/dashboard", headers=bearer(tok)).status_code == 403
    assert client.post("/api/accounts", headers=bearer(tok), json={"name": "x", "type": "debt"}).status_code == 403


def test_tokens_rejected_on_endpoints_that_did_not_opt_in(client):
    tok = make_token(client, A)
    assert client.get("/api/subscriptions/status", headers=bearer(tok)).status_code == 403
    assert client.post("/api/tokens", headers=bearer(tok), json={"name": "x", "scopes": ALL}).status_code == 403


def test_revoked_token_is_401(client):
    tok = make_token(client, A)
    login(A)
    assert client.delete(f"/api/tokens/{tok['id']}").json()["active"] is False
    app.dependency_overrides.pop(get_current_user_id, None)
    assert client.get("/api/accounts", headers=bearer(tok)).status_code == 401
    assert client.get("/api/accounts", headers={"Authorization": "Bearer kx_nope"}).status_code == 401


def test_user_cannot_revoke_someone_elses_token(client):
    tok = make_token(client, A)
    login(B)
    assert client.delete(f"/api/tokens/{tok['id']}").status_code == 404


def test_demo_user_cannot_create_tokens(client):
    login(DEMO_USER_ID)
    assert client.post("/api/tokens", json={"name": "x", "scopes": ALL}).status_code == 403


# ── Audit / rate limit ───────────────────────────────────────

def test_writes_are_audited_reads_are_not(client):
    acc = add_account(A, "A card", "1000.00")
    tok = make_token(client, A)
    client.get("/api/accounts", headers=bearer(tok))
    r = client.post("/api/transactions/manual", headers=bearer(tok),
                    json={"account_id": acc, "amount": 100, "description": "Pago", "category": "payment", "date": "2026-11-03"})
    assert r.status_code == 200
    with Session(database.engine) as s:
        rows = s.exec(select(ApiTokenAudit).where(ApiTokenAudit.user_id == A)).all()
        assert [(x.token_id, x.action, x.detail) for x in rows] == [
            (tok["id"], "POST /api/transactions/manual", "write:payments")]
        assert s.get(ApiToken, tok["id"]).last_used_at is not None


def test_rate_limit_per_token(client, monkeypatch):
    monkeypatch.setattr(api_tokens, "RATE_LIMIT_PER_MIN", 3)
    tok = make_token(client, A)
    codes = [client.get("/api/accounts", headers=bearer(tok)).status_code for _ in range(4)]
    assert codes == [200, 200, 200, 429]


# ── M4 (seguridad 2026-12-17): a stolen session JWT can't mint permanent kx_ tokens ──
# These use REAL session JWTs (ES256, verified by auth.py like in production), not the
# get_current_user_id override: the step-up reads the token's own claims.
import time as _time
from datetime import datetime as _dt, timedelta as _td

import jwt as _jwt
from cryptography.hazmat.primitives.asymmetric import ec as _ec

import auth as _auth
import supabase_admin as _supabase_admin

_KID = "m4-kid"
EMAIL_A = "a@example.test"


@pytest.fixture
def session_keys(monkeypatch):
    private = _ec.generate_private_key(_ec.SECP256R1())
    jwk = _jwt.algorithms.ECAlgorithm.to_jwk(private.public_key(), as_dict=True)
    jwk.update({"kid": _KID, "alg": "ES256", "use": "sig"})
    monkeypatch.setattr(_auth, "_jwks", {_KID: _jwt.PyJWK(jwk)})
    monkeypatch.setattr(_auth, "_jwks_at", _time.monotonic())
    monkeypatch.setattr(_auth, "SUPABASE_URL", "https://example.invalid")
    app.dependency_overrides.clear()
    return private


def session_jwt(private, user=A, signed_in_ago_s=60, method="password", email=EMAIL_A):
    """A Supabase-shaped access token. `amr[].timestamp` is when the user actually signed in;
    a refreshed access token keeps it (iat moves, the sign-in time doesn't)."""
    now = int(_time.time())
    claims = {"sub": user, "aud": "authenticated", "email": email, "iat": now, "exp": now + 3600,
              "session_id": "s-1", "amr": [{"method": method, "timestamp": now - signed_in_ago_s}]}
    return {"Authorization": "Bearer " + _jwt.encode(claims, private, algorithm="ES256", headers={"kid": _KID})}


def tokens_of(user):
    with Session(database.engine) as s:
        return s.exec(select(ApiToken).where(ApiToken.user_id == user)).all()


@pytest.fixture
def password_calls(monkeypatch):
    calls = []

    async def fake_password_ok(email, password):
        calls.append((email, password))
        return email == EMAIL_A and password == "right-password"
    monkeypatch.setattr(_supabase_admin, "password_ok", fake_password_ok)
    return calls


def test_m4_stale_session_without_step_up_cannot_create_token(client, session_keys, password_calls):
    """Signed in 20 min ago (> 15 min) and no password → 403, no row. A wrong password too."""
    set_plan(A)
    stale = session_jwt(session_keys, signed_in_ago_s=20 * 60)
    r = client.post("/api/tokens", headers=stale, json={"name": "stolen", "scopes": ALL})
    assert r.status_code == 403, r.text
    assert "reauth_required" in r.text
    r = client.post("/api/tokens", headers=stale, json={"name": "stolen", "scopes": ALL, "password": "guess"})
    assert r.status_code == 403, r.text
    assert tokens_of(A) == []


def test_m4_create_token_right_after_reauthentication(client, session_keys, password_calls):
    """Fresh sign-in (1 min) → created with no password asked; stale sign-in + the right
    password (checked against Supabase with the JWT's own email) → created."""
    set_plan(A)
    r = client.post("/api/tokens", headers=session_jwt(session_keys, signed_in_ago_s=60), json={"name": "fresh", "scopes": ALL})
    assert r.status_code == 200, r.text
    assert password_calls == []
    stale = session_jwt(session_keys, signed_in_ago_s=3 * 3600)
    r = client.post("/api/tokens", headers=stale, json={"name": "stepup", "scopes": ALL, "password": "right-password"})
    assert r.status_code == 200, r.text
    assert password_calls == [(EMAIL_A, "right-password")]
    assert sorted(t.name for t in tokens_of(A)) == ["fresh", "stepup"]


def test_m4_manual_token_is_born_with_bounded_expiry(client, session_keys):
    """Every manual token: expires_at not NULL and ≤ 90 days."""
    set_plan(A)
    before = _dt.utcnow()
    r = client.post("/api/tokens", headers=session_jwt(session_keys), json={"name": "x", "scopes": ALL})
    assert r.status_code == 200, r.text
    rows = tokens_of(A)
    assert len(rows) == 1 and rows[0].source == "manual"
    exp = rows[0].expires_at
    assert exp is not None
    assert before + _td(days=89) < exp <= _dt.utcnow() + _td(days=90)
    assert r.json()["expires_at"] is not None


def test_m4_token_dies_at_expiry_after_the_session_is_gone(client, session_keys, monkeypatch):
    """The session that minted it is gone (its JWT is never used again); 89 days later the
    token still works, past 90 days it no longer authenticates on a protected endpoint."""
    set_plan(A)
    r = client.post("/api/tokens", headers=session_jwt(session_keys), json={"name": "x", "scopes": ALL})
    assert r.status_code == 200, r.text
    tok = r.json()
    real = _dt

    def at(days):
        class Clock(real):
            @classmethod
            def utcnow(cls):
                return real.utcnow() + _td(days=days)
        monkeypatch.setattr(api_tokens, "datetime", Clock)

    at(89)
    assert client.get("/api/accounts", headers=bearer(tok)).status_code == 200
    at(91)
    r = client.get("/api/accounts", headers=bearer(tok))
    assert r.status_code == 401 and "Expired" in r.text


def test_m4_only_creation_changes_existing_tokens_and_session_keep_working(client, session_keys):
    """Non-breakage: a pre-existing kx_ token with expires_at NULL keeps working (even far in the
    future), and an old session (signed in 3 h ago) still uses the app — list, access, revoke,
    accounts. Creating a token is the ONLY thing that session is refused."""
    set_plan(A)
    legacy_plain = api_tokens.generate_token()
    with Session(database.engine) as s:
        legacy = ApiToken(user_id=A, name="legacy", token_hash=api_tokens.hash_token(legacy_plain), scopes=ALL)
        s.add(legacy); s.commit(); s.refresh(legacy)
        legacy_id = legacy.id
    assert client.get("/api/accounts", headers={"Authorization": f"Bearer {legacy_plain}"}).status_code == 200

    old = session_jwt(session_keys, signed_in_ago_s=3 * 3600)
    assert client.get("/api/tokens/access", headers=old).json()["allowed"] is True
    assert [t["name"] for t in client.get("/api/tokens", headers=old).json()] == ["legacy"]
    assert client.get("/api/accounts", headers=old).status_code == 200
    assert client.get("/api/tokens/audit", headers=old).status_code == 200
    assert client.post("/api/tokens", headers=old, json={"name": "new", "scopes": ALL}).status_code == 403
    assert [t.name for t in tokens_of(A)] == ["legacy"]
    assert client.delete(f"/api/tokens/{legacy_id}", headers=old).json()["active"] is False
    assert client.get("/api/accounts", headers={"Authorization": f"Bearer {legacy_plain}"}).status_code == 401

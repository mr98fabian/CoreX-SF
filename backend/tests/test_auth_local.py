"""Auth verified locally (perf 2026-11-05): valid, expired, bad signature,
demo, kx_ rejected — and the remote fallback never caches an invalid token."""
import asyncio
import time

import jwt
import pytest
from cryptography.hazmat.primitives.asymmetric import ec
from fastapi import HTTPException

import auth

KID = "test-kid"
USER = "12345678-1234-4123-a123-123456789abc"


@pytest.fixture
def keys(monkeypatch):
    private = ec.generate_private_key(ec.SECP256R1())
    public_jwk = jwt.algorithms.ECAlgorithm.to_jwk(private.public_key(), as_dict=True)
    public_jwk.update({"kid": KID, "alg": "ES256", "use": "sig"})
    monkeypatch.setattr(auth, "_jwks", {KID: jwt.PyJWK(public_jwk)})
    monkeypatch.setattr(auth, "_jwks_at", time.monotonic())
    monkeypatch.setattr(auth, "SUPABASE_URL", "https://example.invalid")
    auth._remote_cache.clear()
    return private


def make(private, exp_in=3600, sub=USER, aud="authenticated", kid=KID):
    return jwt.encode({"sub": sub, "aud": aud, "exp": int(time.time()) + exp_in}, private, algorithm="ES256", headers={"kid": kid})


def run(token):
    return asyncio.run(auth.get_current_user_id(f"Bearer {token}"))


def test_valid_token_verifies_locally_without_network(keys, monkeypatch):
    async def boom(*a, **k):
        raise AssertionError("no network call expected")
    monkeypatch.setattr(auth, "_verify_remotely", boom)
    assert run(make(keys)) == USER


def test_expired_token_is_401(keys):
    with pytest.raises(HTTPException) as e:
        run(make(keys, exp_in=-10))
    assert e.value.status_code == 401


def test_bad_signature_is_401(keys):
    other = ec.generate_private_key(ec.SECP256R1())
    with pytest.raises(HTTPException) as e:
        run(make(other))  # same kid, wrong key
    assert e.value.status_code == 401


def test_wrong_audience_is_401(keys):
    with pytest.raises(HTTPException) as e:
        run(make(keys, aud="anon-not-a-user"))
    assert e.value.status_code == 401


def test_garbage_is_401(keys):
    with pytest.raises(HTTPException) as e:
        run("not-a-jwt")
    assert e.value.status_code == 401


def test_demo_token_still_works():
    assert run(auth.DEMO_TOKEN) == auth.DEMO_USER_ID


def test_kx_token_rejected_on_web_endpoints():
    with pytest.raises(HTTPException) as e:
        run("kx_anything")
    assert e.value.status_code == 403


def test_remote_fallback_never_caches_an_invalid_token_as_valid(keys, monkeypatch):
    """Unknown kid → can't verify locally → Supabase decides. A 401 is remembered as a 401 for
    REMOTE_DENY_TTL_S only (B7), never as a valid user; after it, Supabase is asked again."""
    calls = []

    class Resp:
        def __init__(self, code):
            self.status_code = code

        def json(self):
            return {"id": USER}

    class Client:
        def __init__(self, codes):
            self.codes = codes

        async def get(self, *a, **k):
            calls.append(1)
            return Resp(self.codes.pop(0))

    monkeypatch.setattr(auth, "_load_jwks", lambda force=False: {})
    token = make(keys, kid="unknown")
    client = Client([401, 200, 200])
    monkeypatch.setattr(auth, "_client", lambda: client)
    auth._remote_denied.clear()
    with pytest.raises(HTTPException):
        run(token)
    with pytest.raises(HTTPException):
        run(token)  # the 401 is remembered briefly: no second call
    assert len(calls) == 1
    auth._remote_denied.clear()  # the 60 s are over
    assert run(token) == USER  # asked again
    assert run(token) == USER  # now a valid answer is cached
    assert len(calls) == 2


def test_supabase_hiccups_are_not_negatively_cached(keys, monkeypatch):
    """A 5xx from Supabase is not a verdict on the token: the next request asks again (B7)."""
    calls = []

    class Resp:
        def __init__(self, code):
            self.status_code = code

        def json(self):
            return {"id": USER}

    class Client:
        def __init__(self, codes):
            self.codes = codes

        async def get(self, *a, **k):
            calls.append(1)
            return Resp(self.codes.pop(0))

    monkeypatch.setattr(auth, "_load_jwks", lambda force=False: {})
    auth._remote_denied.clear()
    token = make(keys, kid="unknown")
    client = Client([503, 200])
    monkeypatch.setattr(auth, "_client", lambda: client)
    with pytest.raises(HTTPException):
        run(token)
    assert run(token) == USER and len(calls) == 2


def test_remote_cache_never_outlives_exp(keys, monkeypatch):
    class Resp:
        status_code = 200

        def json(self):
            return {"id": USER}

    class Client:
        async def get(self, *a, **k):
            return Resp()

    monkeypatch.setattr(auth, "_load_jwks", lambda force=False: {})
    monkeypatch.setattr(auth, "_client", lambda: Client())
    token = make(keys, exp_in=5, kid="unknown")
    run(token)
    assert auth._remote_cache[token][1] <= jwt.decode(token, options={"verify_signature": False})["exp"]


# ── get_session_claims (M4, 2026-12-17): the step-up reads the verified claims ──

def test_session_claims_are_the_verified_ones(keys):
    stamp = int(time.time()) - 30
    token = jwt.encode({"sub": USER, "aud": "authenticated", "exp": int(time.time()) + 3600,
                        "amr": [{"method": "password", "timestamp": stamp}]}, keys, algorithm="ES256", headers={"kid": KID})
    claims = asyncio.run(auth.get_session_claims(f"Bearer {token}"))
    assert claims["sub"] == USER and claims["amr"][0]["timestamp"] == stamp


def test_session_claims_reject_what_get_current_user_id_rejects(keys):
    for bad, code in ((make(keys, exp_in=-10), 401), (make(ec.generate_private_key(ec.SECP256R1())), 401), ("kx_anything", 403)):
        with pytest.raises(HTTPException) as e:
            asyncio.run(auth.get_session_claims(f"Bearer {bad}"))
        assert e.value.status_code == code


def test_last_sign_in_ignores_junk_and_takes_the_newest():
    import api_tokens
    assert api_tokens.last_sign_in({}) is None
    assert api_tokens.last_sign_in({"amr": ["password", {"timestamp": "1"}, {"timestamp": True}]}) is None
    assert api_tokens.last_sign_in({"amr": [{"timestamp": 10}, {"timestamp": 30}, {"timestamp": 20}]}) == 30
    assert api_tokens.recently_signed_in({"amr": [{"timestamp": 1000}]}, now=1000 + 15 * 60) is True
    assert api_tokens.recently_signed_in({"amr": [{"timestamp": 1000}]}, now=1000 + 15 * 60 + 1) is False


# ── Seguridad bajos 2026-12-17 (B1, B6, B7) ──────────────────────────────────────────

def test_b1_failing_jwks_is_throttled_and_fetched_off_the_event_loop(keys, monkeypatch):
    """Supabase JWKS down: 10 requests with an unknown kid → ≤ 2 fetches (failed attempts count
    for the throttle), and no fetch runs on the event loop's thread."""
    import threading
    import httpx
    fetch_threads = []

    def failing_get(*a, **k):
        fetch_threads.append(threading.get_ident())
        raise httpx.ConnectError("jwks down")

    monkeypatch.setattr(auth.httpx, "get", failing_get)
    monkeypatch.setattr(auth, "_jwks", {})
    monkeypatch.setattr(auth, "_jwks_at", 0.0)
    monkeypatch.setattr(auth, "_jwks_attempted_at", float("-inf"), raising=False)

    async def remote_says_no(token):
        raise HTTPException(status_code=401, detail="Invalid or expired token")
    monkeypatch.setattr(auth, "_verify_remotely", remote_says_no)
    token = make(keys, kid="rotated-kid")

    async def ten_requests():
        for _ in range(10):
            with pytest.raises(HTTPException):
                await auth.get_current_user_id(f"Bearer {token}")
        return threading.get_ident()

    loop_thread = asyncio.run(ten_requests())
    assert 1 <= len(fetch_threads) <= 2
    assert loop_thread not in fetch_threads


def test_b6_deleted_account_jwt_dies_after_a_restart(keys, monkeypatch):
    """Account deleted, then the backend restarts (in-memory DELETED_USERS is empty): its JWT,
    issued before the restart and not yet expired, must NOT verify locally."""
    import supabase_admin
    now = int(time.time())
    deleted, alive, newcomer = USER, "87654321-4321-4321-a321-cba987654321", "11111111-2222-4333-a444-555555555555"
    asked = []

    async def exists(uid):
        asked.append(uid)
        return uid != deleted

    monkeypatch.setenv("SUPABASE_URL", "https://supa.test")
    monkeypatch.setenv("SUPABASE_ANON_KEY", "anon")
    monkeypatch.setenv("SUPABASE_SERVICE_ROLE_KEY", "service")
    monkeypatch.setattr(supabase_admin, "auth_user_exists", exists, raising=False)
    auth.DELETED_USERS.clear()  # "restart": the memory of this process is gone
    monkeypatch.setattr(auth, "PROCESS_STARTED_AT", now - 600, raising=False)  # restarted 10 min ago
    if hasattr(auth, "_boot_checked"):
        auth._boot_checked.clear()

    def jwt_for(sub, iat):
        return jwt.encode({"sub": sub, "aud": "authenticated", "iat": iat, "exp": iat + 3600}, keys,
                          algorithm="ES256", headers={"kid": KID})

    with pytest.raises(HTTPException) as e:
        run(jwt_for(deleted, now - 900))  # issued 15 min ago, before the restart
    assert e.value.status_code == 401
    # a live user's pre-restart token still works, and is asked about once only
    old_alive = jwt_for(alive, now - 900)
    assert run(old_alive) == alive and run(old_alive) == alive
    # a token issued after the restart never needs the check (a deleted user can't get one)
    assert run(jwt_for(newcomer, now)) == newcomer
    assert asked == [deleted, alive]
    auth.DELETED_USERS.clear()


# ── B6 fail-closed 2026-12-19: Supabase down must not let a pre-restart JWT through ──────────

def _b6_outage_setup(monkeypatch, answers):
    """Restarted 10 min ago, admin API configured; auth_user_exists answers from `answers`."""
    import supabase_admin
    asked = []

    async def exists(uid):
        asked.append(uid)
        return answers[0]

    monkeypatch.setenv("SUPABASE_URL", "https://supa.test")
    monkeypatch.setenv("SUPABASE_ANON_KEY", "anon")
    monkeypatch.setenv("SUPABASE_SERVICE_ROLE_KEY", "service")
    monkeypatch.setattr(supabase_admin, "auth_user_exists", exists, raising=False)
    monkeypatch.setattr(auth, "PROCESS_STARTED_AT", time.time() - 600, raising=False)
    monkeypatch.setattr(auth, "_boot_checked", {})
    monkeypatch.setattr(auth, "_boot_failed", {})
    auth.DELETED_USERS.clear()
    return asked


def _pre_restart_jwt(private, sub=USER):
    iat = int(time.time()) - 900  # issued 15 min ago, before the restart
    return jwt.encode({"sub": sub, "aud": "authenticated", "iat": iat, "exp": iat + 3600}, private,
                      algorithm="ES256", headers={"kid": KID})


def test_b6_supabase_down_rejects_but_does_not_mark_deleted(keys, monkeypatch):
    """auth_user_exists → None (outage): a LIVE user's pre-restart JWT gets 401, and the uid is
    not sentenced to DELETED_USERS (the error is not a verdict)."""
    _b6_outage_setup(monkeypatch, [None])
    with pytest.raises(HTTPException) as e:
        run(_pre_restart_jwt(keys))
    assert e.value.status_code == 401
    assert USER not in auth.DELETED_USERS
    assert USER not in auth._boot_checked  # the admit-without-asking cache stays closed


def test_b6_outage_heals_once_the_failure_ttl_expires(keys, monkeypatch):
    """After the failure's TTL, Supabase answers alive → the same JWT enters and is cached."""
    answers = [None]
    asked = _b6_outage_setup(monkeypatch, answers)
    token = _pre_restart_jwt(keys)
    with pytest.raises(HTTPException):
        run(token)
    answers[0] = True  # Supabase is back
    auth._boot_failed[USER] = time.time() - 1  # the failure's TTL has passed
    assert run(token) == USER
    assert run(token) == USER  # cached: not asked again
    assert asked == [USER, USER]
    assert USER not in auth._boot_failed and USER not in auth.DELETED_USERS
    auth.DELETED_USERS.clear()


def test_b6_outage_does_not_hammer_supabase(keys, monkeypatch):
    """Several requests inside the failure window → one admin call, every request rejected."""
    asked = _b6_outage_setup(monkeypatch, [None])
    token = _pre_restart_jwt(keys)
    for _ in range(5):
        with pytest.raises(HTTPException) as e:
            run(token)
        assert e.value.status_code == 401
    assert asked == [USER]
    assert USER not in auth.DELETED_USERS


def test_b6_not_configured_is_the_only_fail_open(keys, monkeypatch):
    """No service-role key: nothing to ask, the pre-restart JWT is admitted (deliberate)."""
    import supabase_admin
    asked = _b6_outage_setup(monkeypatch, [None])
    monkeypatch.setattr(supabase_admin, "configured", lambda: False)
    assert run(_pre_restart_jwt(keys)) == USER
    assert asked == []


def test_b7_garbage_token_is_negatively_cached(keys, monkeypatch):
    """The same junk token 5 times in a row → at most 1 outgoing call to Supabase."""
    calls = []

    class Resp:
        status_code = 401

        def json(self):
            return {}

    class Client:
        async def get(self, *a, **k):
            calls.append(1)
            return Resp()

    monkeypatch.setattr(auth, "_load_jwks", lambda force=False: {})
    monkeypatch.setattr(auth, "_client", lambda: Client())
    if hasattr(auth, "_remote_denied"):
        auth._remote_denied.clear()
    junk = make(ec.generate_private_key(ec.SECP256R1()), kid="never-published")
    for _ in range(5):
        with pytest.raises(HTTPException) as e:
            run(junk)
        assert e.value.status_code == 401
    assert len(calls) <= 1

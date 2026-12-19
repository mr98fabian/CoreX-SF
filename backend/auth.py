"""
KoreX Financial System — Authentication Dependency
Extracted from main.py so all routers can import it directly.

Supabase JWTs are verified LOCALLY (perf 2026-11-05): the project signs them
with an asymmetric key (ES256), whose public JWKS is fetched once from
SUPABASE_URL/auth/v1/.well-known/jwks.json and cached (refreshed every 10 min
or on an unknown key id). Signature, expiry and audience are checked in
process — no HTTPS round trip per request.

Fallback (only if a token can't be verified locally, e.g. a legacy HS256 token
and no SUPABASE_JWT_SECRET): ask Supabase /auth/v1/user once with a shared
client and a 5 s timeout, then cache token→user_id for ≤ 60 s and never past
the token's exp. An invalid token is never cached as valid; Supabase's rejection
is remembered for 60 s (B7).

Trade-off: a locally verified token stays valid until its exp (Supabase
default ≈ 1 h) even if the session is revoked — the standard Supabase JWT model.

Hardening (security lows B1, B6, B7 — 2026-12-17):
  B1  every JWKS fetch attempt, failed or not, starts the 60 s throttle, and the fetch runs in a
      worker thread (asyncio.to_thread), never on the event loop.
  B6  deleted accounts survive a restart: a JWT issued before this process started is checked
      once per user against Supabase (see _deleted_before_boot). Fail-closed (2026-12-19): if
      Supabase can't be asked, that request is rejected (401) and the failure is remembered for
      60 s (no hammering) without marking the user deleted; after that it asks again and heals.
      Only fail-open path left, on purpose: admin API not configured (no service-role key).
  B7  a token Supabase rejects is remembered as rejected for 60 s (by sha256, never the token).
"""
import asyncio
import hashlib
import os
import threading
import time
from typing import Optional

import httpx
import jwt
from fastapi import HTTPException, Header

import supabase_admin


SUPABASE_URL = os.getenv("SUPABASE_URL", "")
SUPABASE_ANON_KEY = os.getenv("SUPABASE_ANON_KEY", "")
SUPABASE_JWT_SECRET = os.getenv("SUPABASE_JWT_SECRET", "")  # only for legacy HS256 projects

# Demo mode constants
DEMO_TOKEN = "demo-stress-test-token"
DEMO_USER_ID = "00000000-0000-4000-a000-000000000001"
# Enabled by default — demo token only accesses a synthetic sandbox account
DEMO_MODE_ENABLED = os.getenv("DEMO_MODE_ENABLED", "true").lower() == "true"

# Personal API tokens (see api_tokens.py) start with this prefix
API_TOKEN_PREFIX = "kx_"

AUDIENCE = "authenticated"
JWKS_TTL_S = 600
JWKS_FORCE_MIN_S = 60  # at most one fetch ATTEMPT a minute, ok or failed (no fetch-flood, B1)
REMOTE_CACHE_TTL_S = 60
REMOTE_DENY_TTL_S = 60  # negative cache for tokens Supabase rejected (B7)
REMOTE_CACHE_MAX = 10_000
BOOT_CHECK_RETRY_S = 60  # Supabase unreachable for the B6 check: reject (fail closed), ask again in a minute
BOOT_SKEW_S = 60  # tolerance between Supabase's clock (iat) and ours
HTTP_TIMEOUT = httpx.Timeout(5.0)

_jwks: dict[str, jwt.PyJWK] = {}
_jwks_at = 0.0
_jwks_attempted_at = float("-inf")  # last fetch attempt, successful or not (B1)
_jwks_lock = threading.Lock()
_remote_cache: dict[str, tuple[str, float]] = {}  # token → (user_id, valid_until)
_remote_denied: dict[str, float] = {}  # sha256(token) → denied_until (B7)
PROCESS_STARTED_AT = time.time()
_boot_checked: dict[str, float] = {}  # user_id → alive per Supabase: admit without asking (B6)
_boot_failed: dict[str, float] = {}  # user_id → couldn't ask Supabase: reject without asking until (B6)
_http: Optional[httpx.AsyncClient] = None


def _client() -> httpx.AsyncClient:
    global _http
    if _http is None:
        _http = httpx.AsyncClient(timeout=HTTP_TIMEOUT)
    return _http


def _load_jwks(force: bool = False) -> dict[str, jwt.PyJWK]:
    """Blocking (lock + possible 5 s fetch): call it from a worker thread, never the event loop.
    Same throttle as routers/google_play.py: one attempt a minute whatever the outcome."""
    global _jwks, _jwks_at, _jwks_attempted_at
    with _jwks_lock:
        now = time.monotonic()
        if now - _jwks_attempted_at < JWKS_FORCE_MIN_S:
            return _jwks  # a failed attempt throttles too: Supabase down ≠ a fetch per request
        if _jwks and not force and now - _jwks_at < JWKS_TTL_S:
            return _jwks
        if not SUPABASE_URL:
            return _jwks
        _jwks_attempted_at = now
        try:
            r = httpx.get(f"{SUPABASE_URL}/auth/v1/.well-known/jwks.json", timeout=HTTP_TIMEOUT)
            r.raise_for_status()
            keys = {k["kid"]: jwt.PyJWK(k) for k in r.json().get("keys", []) if k.get("kid")}
            if keys:
                _jwks, _jwks_at = keys, time.monotonic()
        except (httpx.HTTPError, ValueError, KeyError, jwt.PyJWTError):
            pass  # keep the previous keys; the token may still go to the fallback
        return _jwks


def _kid(header: dict) -> Optional[str]:
    kid = header.get("kid")
    return kid if isinstance(kid, str) else None


async def _refresh_jwks_if_due(token: str) -> None:
    """Fetch the JWKS (in a worker thread) when this token's key is unknown or the set is stale
    and the throttle allows it. Cheap no-op otherwise; _decode_locally then reads the cache."""
    try:
        header = jwt.get_unverified_header(token)
    except jwt.PyJWTError:
        return
    if header.get("alg") not in ("ES256", "RS256") or not SUPABASE_URL:
        return
    now = time.monotonic()
    if now - _jwks_attempted_at < JWKS_FORCE_MIN_S:
        return
    kid = _kid(header)
    unknown = kid not in _jwks
    if unknown or now - _jwks_at >= JWKS_TTL_S:
        await asyncio.to_thread(_load_jwks, unknown)


def _verify_locally(token: str) -> Optional[str]:
    """user_id if the token verifies locally; None if it can't be checked here
    (unknown alg/key). Raises 401 for expired / bad-signature / malformed."""
    claims = _decode_locally(token)
    return claims["sub"] if claims else None


def _decode_locally(token: str) -> Optional[dict]:
    """The verified claims (same checks as _verify_locally); None if they can't be checked here."""
    try:
        header = jwt.get_unverified_header(token)
    except jwt.PyJWTError:
        raise HTTPException(status_code=401, detail="Invalid or expired token")
    alg = header.get("alg", "")
    key = None
    if alg in ("ES256", "RS256"):
        key = _jwks.get(_kid(header))  # never fetches here: _refresh_jwks_if_due did, off the loop
        if key is None:
            return None
    elif alg == "HS256" and SUPABASE_JWT_SECRET:
        key = SUPABASE_JWT_SECRET
    else:
        return None
    try:
        claims = jwt.decode(token, key, algorithms=[alg], audience=AUDIENCE,
                            options={"require": ["exp", "sub"]})
    except jwt.PyJWTError:
        raise HTTPException(status_code=401, detail="Invalid or expired token")
    return claims


def _deny(digest: str, now: float) -> None:
    if len(_remote_denied) > REMOTE_CACHE_MAX:
        _remote_denied.clear()
    _remote_denied[digest] = now + REMOTE_DENY_TTL_S


async def _verify_remotely(token: str) -> str:
    now = time.time()
    hit = _remote_cache.get(token)
    if hit and hit[1] > now:
        return hit[0]
    digest = hashlib.sha256(token.encode("utf-8")).hexdigest()
    if _remote_denied.get(digest, 0.0) > now:  # rejected by Supabase moments ago: don't ask again
        raise HTTPException(status_code=401, detail="Invalid or expired token")
    if not SUPABASE_URL:
        raise HTTPException(status_code=500, detail="SUPABASE_URL not configured")
    try:
        resp = await _client().get(f"{SUPABASE_URL}/auth/v1/user",
                                   headers={"Authorization": f"Bearer {token}", "apikey": SUPABASE_ANON_KEY or token})
    except httpx.HTTPError:
        raise HTTPException(status_code=401, detail="Auth service unreachable")  # not cached: a blip
    if resp.status_code != 200:
        if resp.status_code in (401, 403):  # Supabase's verdict on the token; 5xx/429 are not cached
            _deny(digest, now)
        raise HTTPException(status_code=401, detail="Invalid or expired token")
    uid = resp.json().get("id")
    if not uid:
        _deny(digest, now)
        raise HTTPException(status_code=401, detail="No user id in token")
    # Only valid tokens are cached, for ≤ 60 s and never past their own exp
    try:
        exp = float(jwt.decode(token, options={"verify_signature": False}).get("exp", 0))
    except jwt.PyJWTError:
        exp = 0
    until = min(now + REMOTE_CACHE_TTL_S, exp) if exp else now + REMOTE_CACHE_TTL_S
    if until > now:
        if len(_remote_cache) > REMOTE_CACHE_MAX:
            _remote_cache.clear()
        _remote_cache[token] = (uid, until)
    return uid


async def get_current_user_id(authorization: Optional[str] = Header(None)) -> str:
    """Extract and validate user_id from a Supabase JWT (verified locally)."""
    if not authorization:
        raise HTTPException(status_code=401, detail="Missing Authorization header")

    token = authorization.replace("Bearer ", "") if authorization.startswith("Bearer ") else authorization

    # Default deny for API tokens: only endpoints using api_tokens.require_scope accept them
    if token.startswith(API_TOKEN_PREFIX):
        raise HTTPException(status_code=403, detail="API tokens are not accepted on this endpoint")

    # -- Demo Mode Bypass (only when explicitly enabled via env var) --
    if DEMO_MODE_ENABLED and token == DEMO_TOKEN:
        return DEMO_USER_ID

    await _refresh_jwks_if_due(token)
    uid = _verify_locally(token)
    local = bool(uid)
    uid = uid if uid else await _verify_remotely(token)  # remote: Supabase itself rejects deleted users
    if uid in DELETED_USERS or (local and await _deleted_before_boot(uid, token)):
        # account deleted (routers/account.py): its still-unexpired JWT is dead too
        raise HTTPException(status_code=401, detail="This account was deleted")
    return uid


async def _deleted_before_boot(uid: str, token: str) -> bool:
    """B6: DELETED_USERS lives in memory, so a restart forgets it. Supabase issues no token to a
    deleted user and deletions after boot land in DELETED_USERS, so only a JWT issued before this
    process started (at most ~1 h of them after a deploy) can belong to an account deleted while
    nobody remembers it: for those, ask Supabase's admin API once per user. Alive → never asked
    again in this process. Gone → DELETED_USERS, 401.
    Supabase unreachable (None: network, timeout, 5xx) → FAIL CLOSED: this request is rejected
    (401) but the user is NOT added to DELETED_USERS (an error is not a verdict). The failure is
    remembered in _boot_failed — kept apart from _boot_checked, which admits without asking — for
    BOOT_CHECK_RETRY_S, so an outage doesn't mean one admin call per request; once it expires we
    ask again and an alive answer heals the user for good.
    Admin API not configured (no service-role key) → admit without asking: the one deliberate
    fail-open path left. It's a deployment setting, not an outage — there's nothing to ask, and
    production has the key (account deletion needs it). No table, no migration."""
    try:
        iat = float(jwt.decode(token, options={"verify_signature": False}).get("iat") or 0)
    except (jwt.PyJWTError, TypeError, ValueError):
        iat = 0.0
    now = time.time()
    if iat >= PROCESS_STARTED_AT + BOOT_SKEW_S or _boot_checked.get(uid, 0.0) > now:
        return False
    if not supabase_admin.configured():
        return False  # deliberate fail-open: no admin API to ask (see docstring)
    if _boot_failed.get(uid, 0.0) > now:
        return True  # Supabase failed us moments ago: keep rejecting, don't ask again yet
    exists = await supabase_admin.auth_user_exists(uid)
    if exists is None:
        if len(_boot_failed) > REMOTE_CACHE_MAX:
            _boot_failed.clear()
        _boot_failed[uid] = now + BOOT_CHECK_RETRY_S
        return True  # fail closed, but not a verdict: no DELETED_USERS
    _boot_failed.pop(uid, None)
    if exists is False:
        DELETED_USERS.add(uid)
        return True
    if len(_boot_checked) > REMOTE_CACHE_MAX:
        _boot_checked.clear()
    _boot_checked[uid] = float("inf")
    return False


async def get_session_claims(authorization: Optional[str] = Header(None)) -> dict:
    """The claims of the app session JWT, for step-up checks (routers/tokens.py: minting an API
    token needs a recent sign-in). Same acceptance as get_current_user_id — it runs first, so a
    kx_ token, a bad or expired JWT, or a deleted account fail exactly as there. Read-only:
    nothing is stored and the JWT's lifetime is unchanged. The demo token has no claims."""
    uid = await get_current_user_id(authorization)
    token = (authorization or "").removeprefix("Bearer ").strip()
    if DEMO_MODE_ENABLED and token == DEMO_TOKEN:
        return {"sub": uid}
    claims = _decode_locally(token)
    if claims is None:  # remote fallback: Supabase itself just accepted this exact token
        claims = jwt.decode(token, options={"verify_signature": False})
    return claims


# Users deleted in this process. Supabase stops their refresh tokens at once, but an access JWT
# verified locally stays valid until it expires (≤ 1 h); this closes that window. Per process;
# after a restart, _deleted_before_boot covers the tokens issued before it (B6).
DELETED_USERS: set[str] = set()

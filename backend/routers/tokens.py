"""
Tokens Router — create, list and revoke personal API tokens (see api_tokens.py).

Managed only with the app's normal session: a token can never mint or revoke
tokens. The shared demo user can't create them either (its sandbox is public).

Minting (M4, seguridad 2026-12-17): a stolen session JWT stays valid ≤ 1 h, so POST also needs
a sign-in within the last 15 min or the password in the body (api_tokens.step_up_ok), is
rate-limited per session, and the token is born expiring in 90 days. Listing, revoking and
every other endpoint are unchanged.
"""
from datetime import datetime
from typing import List, Optional

from fastapi import APIRouter, Depends, HTTPException, Request
from fastapi.concurrency import run_in_threadpool
from pydantic import BaseModel, Field as PField
from sqlmodel import Session, select

import database
from database import request_session
from api_tokens import MANUAL_TOKEN_TTL, SCOPES, generate_token, hash_token, step_up_ok
from auth import get_current_user_id, get_session_claims, DEMO_USER_ID
from models import ApiToken, ApiTokenAudit
from plan_guard import ai_access_for
from rate_limit import limiter

router = APIRouter(prefix="/api/tokens", tags=["tokens"])
MAX_ACTIVE_TOKENS = 10


class TokenCreate(BaseModel):
    name: str = PField(min_length=1, max_length=60)
    scopes: List[str] = PField(min_length=1)
    # Step-up when the sign-in is older than 15 min; checked against Supabase, never stored or logged
    password: Optional[str] = PField(default=None, max_length=256, repr=False)


def _public(t: ApiToken) -> dict:
    return {
        "id": t.id, "name": t.name, "scopes": t.scopes,
        "created_at": t.created_at, "last_used_at": t.last_used_at, "revoked_at": t.revoked_at,
        "active": t.revoked_at is None,
        "source": t.source,  # manual | oauth (connected by link from the AI's app)
    }


@router.get("/scopes")
def list_scopes():
    return [{"scope": k, "label": v} for k, v in SCOPES.items()]


@router.get("/audit")
def token_audit(limit: int = 100, user_id: str = Depends(get_current_user_id)):
    """Read-only: the writes the user's AI made with their tokens (owner-scope;
    the demo sees only its own rows). Normal session only — a token can't read
    the audit of itself. Newest first."""
    limit = max(1, min(limit, 200))
    with request_session() as session:
        rows = session.exec(select(ApiTokenAudit).where(ApiTokenAudit.user_id == user_id)
                            .order_by(ApiTokenAudit.created_at.desc()).limit(limit)).all()
        names = {t.id: t.name for t in session.exec(select(ApiToken).where(ApiToken.user_id == user_id)).all()}
        return [{"id": r.id, "token_id": r.token_id, "token_name": names.get(r.token_id), "action": r.action,
                 "scope": r.detail, "summary": r.summary, "note": r.note, "created_at": r.created_at} for r in rows]


@router.get("/access")
def token_access(user_id: str = Depends(get_current_user_id)):
    """What the Settings screen shows: locked (free / demo) or open (paid). The UI
    never decides this itself."""
    if user_id == DEMO_USER_ID:
        return {"allowed": False, "reason": "demo", "plan": "demo"}
    with request_session() as session:
        allowed, plan = ai_access_for(session, user_id)
    return {"allowed": allowed, "reason": None if allowed else "free_plan", "plan": plan}


@router.post("")
@limiter.limit("10/minute")  # key: the session (rate_limit.rate_limit_key); bounds password guessing
async def create_token(request: Request, body: TokenCreate, user_id: str = Depends(get_current_user_id),
                       claims: dict = Depends(get_session_claims)):
    if user_id == DEMO_USER_ID:
        raise HTTPException(status_code=403, detail="Demo accounts can't create API tokens")
    if claims.get("sub") != user_id:
        raise HTTPException(status_code=403, detail="Session mismatch")
    if not await run_in_threadpool(_has_ai_access, user_id):
        raise HTTPException(status_code=403, detail="AI connection requires a paid plan")
    unknown = set(body.scopes) - set(SCOPES)
    if unknown:
        raise HTTPException(status_code=400, detail=f"Unknown scopes: {sorted(unknown)}")
    refused = await step_up_ok(claims, body.password)
    if refused:  # 403, never 401: the app signs out on 401, and the session itself is fine
        raise HTTPException(status_code=403, detail=refused)
    return await run_in_threadpool(_mint, user_id, body)


def _has_ai_access(user_id: str) -> bool:
    with request_session() as session:
        return ai_access_for(session, user_id)[0]


def _mint(user_id: str, body: TokenCreate) -> dict:
    with request_session() as session:
        active = session.exec(select(ApiToken).where(ApiToken.user_id == user_id, ApiToken.revoked_at == None)).all()  # noqa: E711
        if len(active) >= MAX_ACTIVE_TOKENS:
            raise HTTPException(status_code=400, detail=f"Maximum {MAX_ACTIVE_TOKENS} active tokens")
        plain = generate_token()
        row = ApiToken(user_id=user_id, name=body.name.strip(), token_hash=hash_token(plain),
                       scopes=sorted(set(body.scopes)), expires_at=datetime.utcnow() + MANUAL_TOKEN_TTL)
        session.add(row)
        session.commit()
        session.refresh(row)
        # The only time the plain token leaves the server (expires_at only here: list/revoke unchanged)
        return {"token": plain, **_public(row), "expires_at": row.expires_at}


@router.get("")
def list_tokens(user_id: str = Depends(get_current_user_id)):
    with request_session() as session:
        rows = session.exec(select(ApiToken).where(ApiToken.user_id == user_id).order_by(ApiToken.created_at.desc())).all()
        return [_public(t) for t in rows]


@router.delete("/{token_id}")
def revoke_token(token_id: int, user_id: str = Depends(get_current_user_id)):
    with request_session() as session:
        row = session.exec(select(ApiToken).where(ApiToken.id == token_id, ApiToken.user_id == user_id)).first()
        if not row:
            raise HTTPException(status_code=404, detail="Token not found")
        if row.revoked_at is None:
            row.revoked_at = datetime.utcnow()
            session.add(row)
            session.commit()
            session.refresh(row)
        return _public(row)

"""
Auto-sync Plaid — the owner's bank connections (Misión 2026-12-17-autosync-plaid).

  GET    /api/autosync                          my Items (no token, ever) + my last batch
  POST   /api/autosync/link-token               Plaid Link for me; {item_id} = re-login (update mode)
  POST   /api/autosync/items                    exchange Link's public token → my Item (encrypted)
  PUT    /api/autosync/items/{id}/mapping       tie one of the Item's accounts to one of my accounts
  DELETE /api/autosync/items/{id}               disconnect: Plaid item/remove + token wiped
  POST   /api/autosync/run                      sync my Items now (tanda "manual")
  GET    /api/autosync/runs                     my batch log

App session only (get_current_user_id: kx_ API tokens are refused) and every query filters by
the caller's user_id — another user's Item answers 404. With the feature off
(autosync.configured() False) every route answers 404, as if it were not mounted.
The access token is decrypted only inside autosync.py / here for the one Plaid call that needs
it, and never returned, logged or audited (Mission 20, H-01).
"""
from datetime import datetime
from typing import Optional

from fastapi import APIRouter, Depends, HTTPException, Query
from pydantic import BaseModel, Field as PField
from sqlmodel import select

import autosync
from auth import get_current_user_id
from database import request_session
from models import Account, PlaidItem, PlaidSyncRun
from plaid_gateway import PlaidError


def feature_on() -> None:
    if not autosync.configured():
        raise HTTPException(status_code=404, detail="Not Found")


router = APIRouter(prefix="/api/autosync", tags=["autosync"], dependencies=[Depends(feature_on)])


class LinkBody(BaseModel):
    item_id: Optional[int] = None  # our PlaidItem.id: re-login of that Item (update mode)


class ExchangeBody(BaseModel):
    public_token: str = PField(min_length=1, max_length=200)
    institution_name: Optional[str] = PField(default=None, max_length=80)


class MappingBody(BaseModel):
    plaid_account_id: str = PField(min_length=1, max_length=128)
    account_id: Optional[int] = None  # None = untie


def _iso(d: Optional[datetime]) -> Optional[str]:
    return d.isoformat() + "Z" if d else None


def _public(item: PlaidItem, mapped: dict) -> dict:
    return {"id": item.id, "institution_name": item.institution_name, "status": item.status,
            "last_error": item.last_error, "last_synced_at": _iso(item.last_synced_at),
            "accounts": [{**a, "korex_account_id": mapped.get(a.get("plaid_account_id"))}
                         for a in (item.accounts_snapshot or [])]}


def _mine(session, user_id: str, item_pk: int) -> PlaidItem:
    item = session.exec(select(PlaidItem).where(PlaidItem.id == item_pk, PlaidItem.user_id == user_id,
                                                PlaidItem.status != "revoked")).first()
    if not item:
        raise HTTPException(status_code=404, detail="Item not found")
    return item


def _mapped(session, user_id: str) -> dict:
    return {a.plaid_account_id: a.id for a in session.exec(select(Account).where(
        Account.user_id == user_id, Account.plaid_account_id != None)).all()}  # noqa: E711


def _plaid_failed(e: PlaidError):
    return HTTPException(status_code=502, detail={"code": "PLAID_ERROR", "plaid_error": e.code})


@router.get("")
def overview(user_id: str = Depends(get_current_user_id)):
    with request_session() as s:
        items = s.exec(select(PlaidItem).where(PlaidItem.user_id == user_id, PlaidItem.status != "revoked")
                       .order_by(PlaidItem.id)).all()
        last = s.exec(select(PlaidSyncRun).where(PlaidSyncRun.user_id == user_id)
                      .order_by(PlaidSyncRun.id.desc())).first()
        mapped = _mapped(s, user_id)
        return {"enabled": True, "items": [_public(i, mapped) for i in items],
                "last_run": autosync._run_dict(last) if last else None}


@router.post("/link-token")
def link_token(body: LinkBody, user_id: str = Depends(get_current_user_id)):
    gw = autosync.get_gateway()
    with request_session() as s:
        secret = None
        if body.item_id is not None:
            secret = autosync.decrypt_token(_mine(s, user_id, body.item_id).access_token_enc)
    try:
        return gw.create_link_token(user_id, secret)
    except PlaidError as e:
        raise _plaid_failed(e)


@router.post("/items")
def add_item(body: ExchangeBody, user_id: str = Depends(get_current_user_id)):
    gw = autosync.get_gateway()
    try:
        got = gw.exchange_public_token(body.public_token)
    except PlaidError as e:
        raise _plaid_failed(e)
    with request_session() as s:
        item = s.exec(select(PlaidItem).where(PlaidItem.item_id == got["item_id"])).first()
        if item is not None and item.user_id != user_id:
            raise HTTPException(status_code=409, detail="This bank connection belongs to another account")
        if item is None:
            item = PlaidItem(user_id=user_id, item_id=got["item_id"], access_token_enc="")
        item.access_token_enc = autosync.encrypt_token(got["access_token"])
        item.institution_name = body.institution_name or item.institution_name
        item.status, item.last_error, item.updated_at = "active", None, datetime.utcnow()
        del got
        s.add(item)
        s.commit()
        s.refresh(item)
        return _public(item, _mapped(s, user_id))


@router.put("/items/{item_pk:int}/mapping")
def map_account(item_pk: int, body: MappingBody, user_id: str = Depends(get_current_user_id)):
    """Tie (or untie) one of the Item's accounts to one of my KoreX accounts. A new tie resets the
    Item's cursor: the next run replays the history (idempotent by plaid_transaction_id), so the
    account's transactions skipped while it was untied are not lost."""
    with request_session() as s:
        item = _mine(s, user_id, item_pk)
        if body.plaid_account_id not in {a.get("plaid_account_id") for a in item.accounts_snapshot or []}:
            raise HTTPException(status_code=404, detail="Account not in this bank connection")
        for acc in s.exec(select(Account).where(Account.user_id == user_id,
                                                Account.plaid_account_id == body.plaid_account_id)).all():
            acc.plaid_account_id = None
            s.add(acc)
        if body.account_id is not None:
            acc = s.exec(select(Account).where(Account.id == body.account_id, Account.user_id == user_id)).first()
            if not acc:
                raise HTTPException(status_code=404, detail="Account not found")
            acc.plaid_account_id = body.plaid_account_id
            s.add(acc)
            item.cursor = None
            s.add(item)
        s.commit()
        return _public(item, _mapped(s, user_id))


@router.delete("/items/{item_pk:int}")
def remove_item(item_pk: int, user_id: str = Depends(get_current_user_id)):
    with request_session() as s:
        item = _mine(s, user_id, item_pk)
        try:
            autosync.get_gateway().item_remove(autosync.decrypt_token(item.access_token_enc))
        except Exception:
            pass  # already gone at Plaid, or unreachable: our copy is wiped anyway
        item.access_token_enc, item.cursor, item.status = "", None, "revoked"
        item.updated_at = datetime.utcnow()
        s.add(item)
        s.commit()
        return {"id": item.id, "status": item.status}


@router.post("/run")
def run_now(user_id: str = Depends(get_current_user_id)):
    from datetime import timezone
    with request_session() as s:
        tz = autosync.user_timezone(s, user_id)
    local_date = datetime.now(timezone.utc).astimezone(autosync._zone(tz)).date()
    return autosync.run_user(user_id, "manual", local_date, force=True)


@router.get("/runs")
def runs(limit: int = Query(10, ge=1, le=50), user_id: str = Depends(get_current_user_id)):
    with request_session() as s:
        rows = s.exec(select(PlaidSyncRun).where(PlaidSyncRun.user_id == user_id)
                      .order_by(PlaidSyncRun.id.desc()).limit(limit)).all()
        return {"runs": [autosync._run_dict(r) for r in rows]}

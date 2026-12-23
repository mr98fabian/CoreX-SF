"""
Compromisos con fecha — one-time dated commitments that reserve cash in
mission, GPS, calendar and push from a single source (dated_cashflow).

Session or kx_ token: read with read:accounts, writes with write:accounts
(token writes leave an audit summary). DELETE is soft (status → cancelled)
so the history keeps what the user committed to pay.

Cycle closure: try_match_commitments checks if a new transaction matches
a pending commitment (same account, amount within 5% tolerance, date ±3 days).
"""
from datetime import date, timedelta
from decimal import Decimal, ROUND_HALF_UP
from typing import Optional, Literal

from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel, Field as PField
from sqlmodel import select

from database import request_session
from api_tokens import require_scope, audit_summary
from models import Account, Commitment

router = APIRouter(prefix="/api/commitments", tags=["commitments"])

CENT = Decimal("0.01")
MATCH_TOLERANCE = Decimal("0.05")  # 5%
MATCH_DATE_DAYS = 3


class CommitmentCreate(BaseModel):
    name: str = PField(min_length=1, max_length=120)
    amount: Decimal = PField(gt=0, max_digits=14, decimal_places=2)
    due_date: date
    account_id: Optional[int] = None
    note: Optional[str] = None


class CommitmentUpdate(BaseModel):
    name: Optional[str] = PField(default=None, min_length=1, max_length=120)
    amount: Optional[Decimal] = PField(default=None, gt=0, max_digits=14, decimal_places=2)
    due_date: Optional[date] = None
    account_id: Optional[int] = None
    note: Optional[str] = None
    status: Optional[Literal["pending", "fulfilled", "cancelled"]] = None


def _owned_account(session, user_id: str, account_id: Optional[int]):
    if account_id is None:
        return
    acc = session.exec(select(Account).where(Account.id == account_id, Account.user_id == user_id)).first()
    if not acc:
        raise HTTPException(status_code=404, detail="Account not found")


def _get(session, user_id: str, cid: int) -> Commitment:
    row = session.exec(select(Commitment).where(Commitment.id == cid, Commitment.user_id == user_id)).first()
    if not row:
        raise HTTPException(status_code=404, detail="Commitment not found")
    return row


def _public(c: Commitment) -> dict:
    return {
        "id": c.id, "name": c.name, "amount": str(c.amount), "due_date": c.due_date.isoformat(),
        "account_id": c.account_id, "note": c.note, "status": c.status,
        "matched_transaction_id": c.matched_transaction_id,
    }


# ── CRUD ────────────────────────────────────────────────────

@router.get("")
def list_commitments(user_id: str = Depends(require_scope("read:accounts"))):
    with request_session() as session:
        rows = session.exec(select(Commitment).where(Commitment.user_id == user_id)).all()
        rows = sorted(rows, key=lambda c: (c.status != "pending", c.due_date, c.name.lower()))
        return {"items": [_public(c) for c in rows]}


@router.post("")
def create_commitment(body: CommitmentCreate, user_id: str = Depends(require_scope("write:accounts"))):
    with request_session() as session:
        _owned_account(session, user_id, body.account_id)
        row = Commitment(
            user_id=user_id, name=body.name.strip(), amount=body.amount,
            due_date=body.due_date, account_id=body.account_id, note=body.note)
        session.add(row); session.commit(); session.refresh(row)
        audit_summary(f"Creó compromiso {row.name} · ${row.amount:,.2f} · {row.due_date.isoformat()}")
        return _public(row)


@router.patch("/{cid:int}")
def update_commitment(cid: int, body: CommitmentUpdate, user_id: str = Depends(require_scope("write:accounts"))):
    with request_session() as session:
        row = _get(session, user_id, cid)
        changes = body.model_dump(exclude_unset=True)
        if "account_id" in changes:
            _owned_account(session, user_id, changes["account_id"])
        for field, value in changes.items():
            if field == "amount" and value is not None:
                value = Decimal(str(value))
            setattr(row, field, value)
        from datetime import datetime
        row.updated_at = datetime.utcnow()
        session.add(row); session.commit(); session.refresh(row)
        audit_summary(f"Editó compromiso {row.name} · ${row.amount:,.2f} · {row.status}")
        return _public(row)


@router.delete("/{cid:int}")
def cancel_commitment(cid: int, user_id: str = Depends(require_scope("write:accounts"))):
    with request_session() as session:
        row = _get(session, user_id, cid)
        row.status = "cancelled"
        from datetime import datetime
        row.updated_at = datetime.utcnow()
        session.add(row); session.commit(); session.refresh(row)
        audit_summary(f"Canceló compromiso {row.name}")
        return _public(row)


# ── Cycle closure: auto-match ────────────────────────────────

def try_match_commitments(session, user_id: str, tx) -> bool:
    """Try to match a transaction against pending commitments.
    Returns True if a commitment was fulfilled.
    Rules: same account_id, amount within MATCH_TOLERANCE (5%), date within ±MATCH_DATE_DAYS (3)."""
    if tx.account_id is None:
        return False
    tx_amount = abs(Decimal(str(tx.amount)))
    try:
        tx_date = date.fromisoformat(str(tx.date)[:10])
    except (ValueError, TypeError):
        return False
    pending = session.exec(select(Commitment).where(
        Commitment.user_id == user_id, Commitment.status == "pending",
        Commitment.account_id == tx.account_id)
        .order_by(Commitment.due_date, Commitment.id)).all()
    for c in pending:
        # Amount tolerance: within 5%
        diff = abs(tx_amount - c.amount)
        if c.amount > 0 and diff / c.amount > MATCH_TOLERANCE:
            continue
        # Date tolerance: ±3 days
        if abs((tx_date - c.due_date).days) > MATCH_DATE_DAYS:
            continue
        # Match found
        c.status = "fulfilled"
        c.matched_transaction_id = tx.id
        from datetime import datetime
        c.updated_at = datetime.utcnow()
        session.add(c)
        return True
    return False

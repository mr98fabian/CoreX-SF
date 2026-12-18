"""
Cut history — what balance each debt reported at each statement cut.

  POST /api/cuts               record a cut (upsert by account + date)
  GET  /api/cuts?account_id=   the user's cuts, newest first

Base of the Corte en Cero ritual: `streak()` counts consecutive $0 cuts.
"""
from datetime import date, datetime
from decimal import Decimal
from typing import Literal, Optional

from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel, Field as PField
from sqlmodel import select

from api_tokens import audit_summary, require_scope
from database import request_session
from models import Account, CutHistory
from routers.engagement import award_once, revoke

router = APIRouter(prefix="/api", tags=["cuts"])


class CutIn(BaseModel):
    account_id: int
    cut_date: date
    reported_balance: Decimal = PField(ge=0, max_digits=14, decimal_places=2)
    source: Literal["operador-ia", "manual", "automatica"] = "manual"
    # The statement's own minimum and due date. Omitted = keep what was stored.
    statement_minimum: Optional[Decimal] = PField(default=None, ge=0, max_digits=14, decimal_places=2)
    statement_due_date: Optional[date] = None


def _out(c: CutHistory) -> dict:
    return {"id": c.id, "account_id": c.account_id, "cut_date": c.cut_date.isoformat(),
            "reported_balance": float(c.reported_balance), "was_zero": c.was_zero, "source": c.source,
            "statement_minimum": float(c.statement_minimum) if c.statement_minimum is not None else None,
            "statement_due_date": c.statement_due_date.isoformat() if c.statement_due_date else None}


def streak(session, user_id: str) -> Optional[int]:
    """Consecutive $0 cuts going back from the user's most recent cut (all their
    cards, chronological). None when there is no cut at all."""
    cuts = session.exec(select(CutHistory).where(CutHistory.user_id == user_id)
                        .order_by(CutHistory.cut_date.desc(), CutHistory.id.desc())).all()
    if not cuts:
        return None
    n = 0
    for c in cuts:
        if not c.was_zero:
            break
        n += 1
    return n


def account_streaks(cuts: list[CutHistory]) -> dict[int, int]:
    """Per account: consecutive $0 cuts from its latest cut backwards."""
    out: dict[int, int] = {}
    done: set[int] = set()
    for c in sorted(cuts, key=lambda c: (c.cut_date, c.id or 0), reverse=True):
        if c.account_id in done:
            continue
        if c.was_zero:
            out[c.account_id] = out.get(c.account_id, 0) + 1
        else:
            out.setdefault(c.account_id, 0)
            done.add(c.account_id)
    return out


def upsert_cut(session, user_id: str, acc: Account, cut_date: date, reported_balance: Decimal, source: str,
               statement_minimum: Optional[Decimal] = None, statement_due_date: Optional[date] = None,
               commit: bool = True):
    """Record a cut (upsert by account + date) and its $0-cut points. ONE rule for POST /api/cuts
    and the auto-sync (autosync.py). `acc` must already be the user's debt. Returns
    (cut, created, changed): changed = False when the stored row already said exactly this, in
    which case nothing is written (a repeated sync is a no-op). commit=False only flushes: the
    auto-sync commits each Item as one transaction."""
    cut = session.exec(select(CutHistory).where(CutHistory.account_id == acc.id,
                                                CutHistory.cut_date == cut_date)).first()
    created = cut is None
    if created:
        cut = CutHistory(user_id=user_id, account_id=acc.id, cut_date=cut_date)
    before = (cut.reported_balance, cut.statement_minimum, cut.statement_due_date)
    cut.reported_balance = reported_balance
    cut.was_zero = reported_balance == 0
    if statement_minimum is not None:
        cut.statement_minimum = statement_minimum
    if statement_due_date is not None:
        cut.statement_due_date = statement_due_date
    changed = created or before != (cut.reported_balance, cut.statement_minimum, cut.statement_due_date)
    if not changed and source == "automatica":
        return cut, False, False  # same statement again: keep the row (and whoever recorded it) as is
    cut.source = source
    session.add(cut)
    if commit:
        session.commit()
        session.refresh(cut)
    else:
        session.flush()  # the id, for the points ref
    if cut.was_zero:
        award_once(session, user_id, "cut_zero", f"cut:{cut.id}")
    else:
        revoke(session, user_id, "cut_zero", f"cut:{cut.id}")  # corrected to non-zero: no points
    if commit:
        session.commit()
    return cut, created, changed


@router.post("/cuts")
def record_cut(body: CutIn, user_id: str = Depends(require_scope("write:accounts"))):
    with request_session() as session:
        acc = session.exec(select(Account).where(Account.id == body.account_id, Account.user_id == user_id)).first()
        if not acc:
            raise HTTPException(status_code=404, detail="Account not found")
        if acc.type != "debt":
            raise HTTPException(status_code=422, detail="Cuts are only recorded for debts")
        cut, created, _ = upsert_cut(session, user_id, acc, body.cut_date, body.reported_balance, body.source,
                                     body.statement_minimum, body.statement_due_date)
        audit_summary(f"Corte de {acc.name} el {body.cut_date.isoformat()}: "
                      + ("$0" if cut.was_zero else "saldo reportado") + ("" if created else " (actualizado)"))
        return {**_out(cut), "created": created}


@router.get("/cuts")
def list_cuts(account_id: Optional[int] = None, user_id: str = Depends(require_scope("read:accounts"))):
    with request_session() as session:
        q = select(CutHistory).where(CutHistory.user_id == user_id)
        if account_id is not None:
            q = q.where(CutHistory.account_id == account_id)
        cuts = session.exec(q.order_by(CutHistory.cut_date.desc(), CutHistory.id.desc())).all()
        streaks = account_streaks(cuts)
        return {"cuts": [_out(c) for c in cuts], "streaks": {str(k): v for k, v in streaks.items()}}

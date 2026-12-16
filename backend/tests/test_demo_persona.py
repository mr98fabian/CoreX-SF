import pytest
"""María is the one fictional persona shared by the public landing and the demo.
The landing quotes her plan (KxLanding.tsx: $18,400, 4 cards, 15 months to $0);
this pins the engine to those numbers so they can never silently drift."""
from datetime import date

from routers import demo

EXPENSES = [c for c in demo.MARIA["cashflows"] if c[2] != "income"]
INCOME = [c for c in demo.MARIA["cashflows"] if c[2] == "income"]


def _load(client, h):
    for a in demo.MARIA["accounts"]:
        body = dict(name=a[0], type=a[1], balance=a[2], interest_rate=a[3])
        if a[1] == "debt":
            body.update(min_payment=a[4], due_day=a[5], closing_day=a[6], credit_limit=a[13],
                        debt_subtype=a[9], interest_type=a[8])
        assert client.post("/api/accounts", headers=h, json=body).status_code == 200
    for n, amt, cat, freq, var, dom, dow, moy in INCOME + EXPENSES:
        r = client.post("/api/cashflow", headers=h, json=dict(
            name=n, amount=amt, category=cat, frequency=freq, is_variable=var,
            day_of_month=dom, day_of_week=dow, month_of_year=moy, is_income=cat == "income"))
        assert r.status_code == 200


# Misión 17: THE plan is the cash route from a real day (D4), so the landing's figures are the
# engine's output on a fixed day (the 2026-11-24 audit case), pinned here.
LANDING_DAY = date(2026, 11, 24)
MARIA_MONTHS = 15
MARIA_INTEREST_AVOIDED = 30773  # V3: ±$1 rounding shift from reserve change (was 30774)
# The landing's calendar curve (KxLanding.tsx EXAMPLE_TIMELINE): month-end total balance, rounded.
# V3 (2026-12-16): unknown statement → minimum only; slightly different reserve/attack timing → ±$1-2 rounding shift
MARIA_TIMELINE = [17868, 15669, 14480, 13450, 12397, 11321, 10221, 9096, 7946, 6771, 5571, 4347, 3097, 1704, 401, 0]


@pytest.fixture(autouse=True)
def _landing_day(monkeypatch):
    import helpers
    monkeypatch.setattr(helpers, "today", lambda: LANDING_DAY)


def test_maria_plan_matches_the_landing(client, auth_headers):
    from sqlmodel import SQLModel
    import database
    SQLModel.metadata.drop_all(database.engine)
    SQLModel.metadata.create_all(database.engine)
    _load(client, auth_headers)
    debts = [a for a in demo.MARIA["accounts"] if a[1] == "debt"]
    assert len(debts) == 4 and sum(a[2] for a in debts) == 18400

    path = client.get("/api/velocity/freedom-path", headers=auth_headers).json()
    free = date.fromisoformat(path["freedom_date"])
    today = LANDING_DAY
    assert (free.year - today.year) * 12 + free.month - today.month == MARIA_MONTHS
    assert [round(t["total_balance"]) for t in path["timeline"]] == MARIA_TIMELINE
    compare = client.get("/api/velocity/compare", headers=auth_headers).json()
    assert round(compare["ahorro"]["intereses"]) == MARIA_INTEREST_AVOIDED


# María's daily-interest line on the landing (KxLanding.tsx EXAMPLE_DAILY_*):
# "antes" = today's balances, "hoy" = month 12 of her plan (timeline[11]).
MARIA_DAILY_BEFORE = 13.12
MARIA_DAILY_MONTH12 = 2.81  # was 2.95 before the bug Amex fix


def test_maria_daily_interest_matches_the_landing(client, auth_headers):
    from decimal import Decimal
    from sqlmodel import SQLModel
    import database
    from velocity_engine import daily_interest
    SQLModel.metadata.drop_all(database.engine)
    SQLModel.metadata.create_all(database.engine)
    _load(client, auth_headers)
    debts = [type("D", (), {"balance": Decimal(str(a[2])), "interest_rate": Decimal(str(a[3]))})
             for a in demo.MARIA["accounts"] if a[1] == "debt"]
    before = float(daily_interest(debts)["total"].quantize(Decimal("0.01")))
    path = client.get("/api/velocity/freedom-path", headers=auth_headers).json()
    month12 = path["timeline"][11]["daily_interest"]
    assert before == MARIA_DAILY_BEFORE and month12 == MARIA_DAILY_MONTH12
    assert client.get("/api/dashboard", headers=auth_headers).json()["total_daily_interest"] == MARIA_DAILY_BEFORE

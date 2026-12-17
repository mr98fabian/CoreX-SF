"""
Plaid gateway — the ONLY place that talks to Plaid (plaid-python). Plain dicts in and out, so
autosync.py stays testable with a fake. Stateless: it never keeps an access token (Mission 20,
H-01: one process-global token let a user read another user's bank). Every call receives the
token of ONE Item of ONE user, decrypted by autosync.py just for that call.

Errors come out as PlaidError(code): only Plaid's error_code (e.g. ITEM_LOGIN_REQUIRED), never
the request, the body or the token.

Environment: PLAID_CLIENT_ID, PLAID_SECRET, PLAID_ENV (sandbox | production; default sandbox).
"""
import json
import os
from datetime import date
from decimal import Decimal
from typing import Optional

PRODUCTS = ("transactions", "liabilities")


class PlaidError(Exception):
    """A Plaid failure reduced to its error code (safe to store and log)."""

    def __init__(self, code: str):
        super().__init__(code)
        self.code = code


def credentials_present() -> bool:
    return bool(os.getenv("PLAID_CLIENT_ID", "").strip() and os.getenv("PLAID_SECRET", "").strip())


def environment() -> str:
    env = os.getenv("PLAID_ENV", "sandbox").strip().lower()
    return env if env in ("sandbox", "production") else "sandbox"


def _dec(v) -> Optional[Decimal]:
    return None if v is None else Decimal(str(v))


def _day(v) -> Optional[date]:
    if v is None or isinstance(v, date):
        return v
    return date.fromisoformat(str(v)[:10])


def _code(exc) -> str:
    """Plaid's error_code from an ApiException body; the exception type otherwise."""
    body = getattr(exc, "body", None)
    if body:
        try:
            return str(json.loads(body).get("error_code") or "PLAID_ERROR")[:64]
        except (ValueError, AttributeError):
            pass
    return type(exc).__name__[:64]


class PlaidGateway:
    def __init__(self):
        import plaid
        from plaid.api import plaid_api
        host = plaid.Environment.Production if environment() == "production" else plaid.Environment.Sandbox
        config = plaid.Configuration(host=host, api_key={"clientId": os.getenv("PLAID_CLIENT_ID", ""),
                                                         "secret": os.getenv("PLAID_SECRET", "")})
        self._api = plaid_api.PlaidApi(plaid.ApiClient(config))

    def _call(self, fn, request):
        try:
            return fn(request).to_dict()
        except Exception as exc:  # plaid.ApiException, network errors…
            raise PlaidError(_code(exc)) from None  # `from None`: the original carries the request

    # ── Link ──
    def create_link_token(self, user_id: str, access_token: Optional[str] = None) -> dict:
        from plaid.model.country_code import CountryCode
        from plaid.model.link_token_create_request import LinkTokenCreateRequest
        from plaid.model.link_token_create_request_user import LinkTokenCreateRequestUser
        from plaid.model.products import Products
        kw = dict(user=LinkTokenCreateRequestUser(client_user_id=user_id), client_name="KoreX",
                  country_codes=[CountryCode("US")], language="es")
        if access_token:  # update mode (re-login): no products
            kw["access_token"] = access_token
        else:
            kw["products"] = [Products(p) for p in PRODUCTS]
        r = self._call(self._api.link_token_create, LinkTokenCreateRequest(**kw))
        return {"link_token": r["link_token"], "expiration": str(r.get("expiration"))}

    def exchange_public_token(self, public_token: str) -> dict:
        from plaid.model.item_public_token_exchange_request import ItemPublicTokenExchangeRequest
        r = self._call(self._api.item_public_token_exchange, ItemPublicTokenExchangeRequest(public_token=public_token))
        return {"access_token": r["access_token"], "item_id": r["item_id"]}

    def item_remove(self, access_token: str) -> None:
        from plaid.model.item_remove_request import ItemRemoveRequest
        self._call(self._api.item_remove, ItemRemoveRequest(access_token=access_token))

    # ── Data ──
    def accounts(self, access_token: str) -> list:
        from plaid.model.accounts_get_request import AccountsGetRequest
        r = self._call(self._api.accounts_get, AccountsGetRequest(access_token=access_token))
        return [{"account_id": a["account_id"], "name": a.get("official_name") or a.get("name"),
                 "mask": a.get("mask"), "type": str(a.get("type")), "subtype": str(a.get("subtype")),
                 "available": _dec(a["balances"].get("available")), "current": _dec(a["balances"].get("current"))}
                for a in r["accounts"]]

    def liabilities(self, access_token: str) -> list:
        from plaid.model.liabilities_get_request import LiabilitiesGetRequest
        r = self._call(self._api.liabilities_get, LiabilitiesGetRequest(access_token=access_token))
        return [{"account_id": c["account_id"],
                 "last_statement_issue_date": _day(c.get("last_statement_issue_date")),
                 "last_statement_balance": _dec(c.get("last_statement_balance")),
                 "minimum_payment_amount": _dec(c.get("minimum_payment_amount")),
                 "next_payment_due_date": _day(c.get("next_payment_due_date"))}
                for c in (r.get("liabilities") or {}).get("credit") or []]

    def transactions_sync(self, access_token: str, cursor: Optional[str]) -> dict:
        from plaid.model.transactions_sync_request import TransactionsSyncRequest
        kw = {"access_token": access_token, "count": 500}
        if cursor:
            kw["cursor"] = cursor
        r = self._call(self._api.transactions_sync, TransactionsSyncRequest(**kw))

        def tx(t):
            pfc = t.get("personal_finance_category") or {}
            cat = t.get("category") or []
            return {"transaction_id": t["transaction_id"], "account_id": t["account_id"],
                    "amount": _dec(t["amount"]), "date": str(t["date"])[:10], "name": t.get("name") or "",
                    "merchant_name": t.get("merchant_name"), "pending": bool(t.get("pending")),
                    "category": (cat[0] if cat else None) or pfc.get("primary")}
        return {"added": [tx(t) for t in r.get("added", [])], "modified": [tx(t) for t in r.get("modified", [])],
                "removed": [{"transaction_id": t["transaction_id"]} for t in r.get("removed", [])],
                "next_cursor": r["next_cursor"], "has_more": bool(r.get("has_more"))}

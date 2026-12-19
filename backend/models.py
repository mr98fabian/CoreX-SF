from typing import Optional, List
from datetime import date, datetime
from decimal import Decimal
from sqlmodel import Field, SQLModel, Relationship, Column, JSON
from sqlalchemy import Boolean, String, Text, UniqueConstraint, true as sa_true
from sqlalchemy.dialects.postgresql import UUID as PG_UUID
import uuid

class User(SQLModel, table=True):
    __tablename__ = "users"
    id: Optional[int] = Field(default=None, primary_key=True)
    name: str
    email: str
    shield_target: Decimal = Field(default=1000.00, max_digits=14, decimal_places=2)

class Account(SQLModel, table=True):
    __tablename__ = "accounts"
    id: Optional[int] = Field(default=None, primary_key=True)
    user_id: Optional[str] = Field(default=None, sa_column=Column(PG_UUID(as_uuid=False), index=True, nullable=False))
    name: str
    type: str = Field(description="debt, checking, savings")
    balance: Decimal = Field(default=0, max_digits=14, decimal_places=2)
    interest_rate: Decimal = Field(default=0, max_digits=5, decimal_places=2)
    min_payment: Decimal = Field(default=0, max_digits=14, decimal_places=2)
    payment_frequency: str = Field(default="monthly", description="monthly, biweekly, weekly")
    due_day: Optional[int] = Field(default=None, description="Day of the month the payment is due")
    closing_day: Optional[int] = Field(default=None, description="Day of the month the statement closes")
    is_velocity_target: bool = Field(default=False)
    plaid_account_id: Optional[str] = Field(default=None, index=True)
    
    # Loan Classification Fields
    interest_type: str = Field(default="revolving", description="fixed (amortized) or revolving (daily balance)")
    debt_subtype: str = Field(default="credit_card", description="credit_card, heloc, auto_loan, mortgage, personal_loan, student_loan")
    
    # Fixed-Loan Only Fields (Amortization)
    original_amount: Optional[Decimal] = Field(default=None, max_digits=14, decimal_places=2, description="Original loan principal")
    loan_term_months: Optional[int] = Field(default=None, description="Total loan term in months")
    remaining_months: Optional[int] = Field(default=None, description="Months remaining on the loan")
    
    # Credit Card / Revolving Specific
    credit_limit: Optional[Decimal] = Field(default=None, max_digits=14, decimal_places=2, description="Credit limit for revolving accounts (credit cards, HELOCs)")
    apy: Optional[Decimal] = Field(default=None, max_digits=5, decimal_places=2, description="Annual Percentage Yield for savings/checking accounts")
    logo_url: Optional[str] = Field(default=None, sa_column=Column(Text, nullable=True))  # official logo (Plaid): https or data:image base64
    
    transactions: List["Transaction"] = Relationship(back_populates="account")

class CashflowItem(SQLModel, table=True):
    __tablename__ = "cashflow_items"
    id: Optional[int] = Field(default=None, primary_key=True)
    user_id: Optional[str] = Field(default=None, sa_column=Column(PG_UUID(as_uuid=False), index=True, nullable=False))
    name: str
    amount: Decimal = Field(default=0, max_digits=14, decimal_places=2)
    category: str  # "income" or "expense"
    frequency: str = Field(default="monthly") # weekly, biweekly, monthly, annually
    is_variable: bool = Field(default=False)
    
    # Advanced Recurring Fields
    day_of_month: int = Field(default=1) # Default for monthly
    day_of_week: Optional[int] = Field(default=None) # 0=Monday, 6=Sunday
    date_specific_1: Optional[int] = Field(default=None) # e.g. 15
    date_specific_2: Optional[int] = Field(default=None) # e.g. 30
    month_of_year: Optional[int] = Field(default=None) # 1-12 for annual

    # Auto-execute support
    account_id: Optional[int] = Field(default=None, foreign_key="accounts.id")
    is_income: bool = Field(default=False)
    last_executed_date: Optional[str] = Field(default=None, description="ISO date of last auto-execution")
    snooze_until: Optional[str] = Field(default=None, description="ISO datetime until which this item's confirmation is snoozed")

class Transaction(SQLModel, table=True):
    __tablename__ = "transactions"
    id: Optional[int] = Field(default=None, primary_key=True)
    user_id: Optional[str] = Field(default=None, sa_column=Column(PG_UUID(as_uuid=False), index=True, nullable=False))
    account_id: Optional[int] = Field(default=None, foreign_key="accounts.id")
    date: str # ISO format YYYY-MM-DD
    amount: Decimal = Field(default=0, max_digits=14, decimal_places=2) # Positivo = Ingreso/Pago a Deuda, Negativo = Gasto
    description: str
    category: str # salary, food, rent, payment, etc.
    plaid_transaction_id: Optional[str] = Field(default=None, unique=True, index=True)
    
    account: Optional[Account] = Relationship(back_populates="transactions")

class MovementLog(SQLModel, table=True):
    __tablename__ = "movement_log"
    id: Optional[int] = Field(default=None, primary_key=True)
    user_id: Optional[str] = Field(default=None, sa_column=Column(PG_UUID(as_uuid=False), index=True, nullable=False))
    movement_key: str = Field(index=True) # Unique key for the movement (e.g., "pump-salary-2024-02-01")
    title: str
    amount: Decimal = Field(max_digits=14, decimal_places=2)
    date_planned: str # ISO format
    date_executed: str # ISO format
    status: str = Field(default="executed") # executed, verified
    verified_transaction_id: Optional[int] = Field(default=None, foreign_key="transactions.id")

class Subscription(SQLModel, table=True):
    __tablename__ = "subscriptions"
    id: Optional[int] = Field(default=None, primary_key=True)
    user_id: Optional[str] = Field(default=None, sa_column=Column(PG_UUID(as_uuid=False), index=True, nullable=False, unique=True))
    plan: str = Field(default="starter", description="starter, velocity, accelerator, freedom")
    status: str = Field(default="active", description="active, cancelled, past_due, expired, paused")
    ls_subscription_id: Optional[str] = Field(default=None, index=True)
    ls_customer_id: Optional[str] = Field(default=None)
    current_period_end: Optional[str] = Field(default=None, description="ISO 8601 datetime")
    update_payment_method_url: Optional[str] = Field(default=None)
    customer_portal_url: Optional[str] = Field(default=None)
    created_at: Optional[str] = Field(default=None)
    updated_at: Optional[str] = Field(default=None)
    # Which store charges this row: stripe (web), google_play (Android), apple (future)
    store_source: str = Field(default="stripe", sa_column=Column(String, nullable=False, server_default="stripe"))
    # Play Billing purchase token, verified server-side (routers/google_play.py); one row per token
    gp_purchase_token: Optional[str] = Field(default=None, sa_column=Column(String, nullable=True, unique=True, index=True))

class UserSettings(SQLModel, table=True):
    __tablename__ = "user_settings"
    id: Optional[int] = Field(default=None, primary_key=True)
    user_id: Optional[str] = Field(default=None, sa_column=Column(PG_UUID(as_uuid=False), index=True, nullable=False, unique=True))
    onboarding_complete: bool = Field(default=False)
    shield_target: Decimal = Field(default=Decimal("1000.00"), max_digits=14, decimal_places=2)
    attack_percentage: Decimal = Field(default=Decimal("20"), max_digits=5, decimal_places=2)
    # Push notices on the phone (push_engine.py). On by default; the engine always respects it.
    push_enabled: bool = Field(default=True, sa_column=Column(Boolean, nullable=False, server_default=sa_true()))
    # Notice e-mails (email_engine.py): the channel for whoever push doesn't reach. On by default.
    email_enabled: bool = Field(default=True, sa_column=Column(Boolean, nullable=False, server_default=sa_true()))
    # Notice families (push_engine.FAMILY), on top of the channel switches: plan = corte + mision,
    # progreso = celebracion + dia_paga. On by default; off = nothing of that family on any channel.
    notify_plan: bool = Field(default=True, sa_column=Column(Boolean, nullable=False, server_default=sa_true()))
    notify_progreso: bool = Field(default=True, sa_column=Column(Boolean, nullable=False, server_default=sa_true()))
    # The app's language and time zone, synced by the app (PUT /api/push/email): e-mail copy and quiet hours
    language: str = Field(default="es", sa_column=Column(String(8), nullable=False, server_default="es"))
    timezone: Optional[str] = Field(default=None, sa_column=Column(String(64), nullable=True))


class PushDevice(SQLModel, table=True):
    """A phone that can receive the user's push notices (FCM token). dead_at = FCM said the token
    is invalid: never used again."""
    __tablename__ = "push_devices"
    id: Optional[int] = Field(default=None, primary_key=True)
    user_id: Optional[str] = Field(default=None, sa_column=Column(PG_UUID(as_uuid=False), index=True, nullable=False))
    fcm_token: str = Field(sa_column=Column(String(512), nullable=False, unique=True, index=True))
    platform: str = Field(default="android", max_length=16)
    timezone: str = Field(default="America/Chicago", max_length=64)  # IANA, as the phone reports it
    language: str = Field(default="es", max_length=8)  # the app's language (es | en): push copy follows it
    created_at: datetime = Field(default_factory=datetime.utcnow)
    updated_at: datetime = Field(default_factory=datetime.utcnow)
    last_seen_at: datetime = Field(default_factory=datetime.utcnow)
    dead_at: Optional[datetime] = Field(default=None)


class PushLog(SQLModel, table=True):
    """Every push notice sent: the dedup (user, kind, key) and the 1-a-day cap per family (local_date)."""
    __tablename__ = "push_log"
    __table_args__ = (UniqueConstraint("user_id", "kind", "dedup_key", name="uq_push_log_user_kind_key"),)
    id: Optional[int] = Field(default=None, primary_key=True)
    user_id: Optional[str] = Field(default=None, sa_column=Column(PG_UUID(as_uuid=False), index=True, nullable=False))
    kind: str = Field(max_length=16)          # mision | corte | celebracion | dia_paga
    family: Optional[str] = Field(default=None, max_length=16)  # plan | progreso: the 1-a-day cap is per family
    dedup_key: str = Field(max_length=64)     # mission/payday: the day; cut: account:cut date; celebration: account
    local_date: date                          # the user's own day when it was sent
    sent_at: datetime = Field(default_factory=datetime.utcnow)


class EmailLog(SQLModel, table=True):
    """Every notice e-mail attempt, mirror of push_log. status: sent | dry_run (count for the cap
    and the dedup) | error (provider failed: kept for the record, retried next hour)."""
    __tablename__ = "email_log"
    id: Optional[int] = Field(default=None, primary_key=True)
    user_id: Optional[str] = Field(default=None, sa_column=Column(PG_UUID(as_uuid=False), index=True, nullable=False))
    kind: str = Field(max_length=16)          # mision | corte | celebracion | dia_paga
    family: Optional[str] = Field(default=None, max_length=16)  # plan | progreso, as push_log
    dedup_key: str = Field(max_length=64)     # same keys as push_log
    language: str = Field(default="es", max_length=8)
    status: str = Field(max_length=16)
    detail: Optional[str] = Field(default=None, max_length=200)  # provider error (never the address)
    local_date: date
    sent_at: datetime = Field(default_factory=datetime.utcnow)


class TransactionCreate(SQLModel):
    account_id: int
    amount: Decimal
    description: str
    category: str
    date: str = Field(default_factory=lambda: datetime.now().strftime("%Y-%m-%d"))
    # Two-sided payment: the non-debt account the money leaves from (optional, legacy = None)
    funding_account_id: Optional[int] = None



class ApiToken(SQLModel, table=True):
    """Personal API token. Only the SHA-256 of the token is stored; the plain
    value is shown once at creation and never persisted or logged."""
    __tablename__ = "api_tokens"
    id: Optional[int] = Field(default=None, primary_key=True)
    user_id: Optional[str] = Field(default=None, sa_column=Column(PG_UUID(as_uuid=False), index=True, nullable=False))
    name: str
    token_hash: str = Field(index=True, unique=True, max_length=64)
    scopes: List[str] = Field(default_factory=list, sa_column=Column(JSON, nullable=False))
    created_at: datetime = Field(default_factory=datetime.utcnow)
    last_used_at: Optional[datetime] = Field(default=None)
    revoked_at: Optional[datetime] = Field(default=None)
    # OAuth (routers/oauth.py): NULL = never expires (every token created by hand);
    # OAuth access tokens expire and are rotated by refresh.
    expires_at: Optional[datetime] = Field(default=None)
    source: str = Field(default="manual", sa_column=Column(String, nullable=False, server_default="manual"))  # manual | oauth


class OAuthClient(SQLModel, table=True):
    """An OAuth client registered through RFC 7591 (Claude, ChatGPT…). Public clients have
    no secret; a confidential one keeps only sha256(secret)."""
    __tablename__ = "oauth_clients"
    id: Optional[int] = Field(default=None, primary_key=True)
    client_id: str = Field(index=True, unique=True, max_length=64)
    client_name: str = Field(max_length=60)
    client_metadata: dict = Field(default_factory=dict, sa_column=Column(JSON, nullable=False))
    secret_hash: Optional[str] = Field(default=None, max_length=64)
    created_at: datetime = Field(default_factory=datetime.utcnow)


class OAuthCode(SQLModel, table=True):
    """Both short-lived authorize artefacts, hashed: kind='request' is the consent handle
    (validated /oauth/authorize parameters, ≤10 min); kind='code' is the authorization code
    (one use, ≤10 min, bound to client + user + redirect_uri + code_challenge + scopes)."""
    __tablename__ = "oauth_codes"
    id: Optional[int] = Field(default=None, primary_key=True)
    kind: str = Field(max_length=10)
    token_hash: str = Field(index=True, unique=True, max_length=64)
    client_id: str = Field(index=True, max_length=64)
    user_id: Optional[str] = Field(default=None, sa_column=Column(PG_UUID(as_uuid=False), index=True, nullable=True))
    redirect_uri: str
    code_challenge: str = Field(max_length=128)
    scopes: List[str] = Field(default_factory=list, sa_column=Column(JSON, nullable=False))
    state: Optional[str] = Field(default=None)
    resource: Optional[str] = Field(default=None)
    expires_at: datetime
    used_at: Optional[datetime] = Field(default=None)
    created_at: datetime = Field(default_factory=datetime.utcnow)


class OAuthRefreshToken(SQLModel, table=True):
    """Refresh tokens (sha256 only). One family per consent: every refresh rotates (the old
    row gets replaced_by_id); presenting a rotated or revoked one revokes the whole family
    and its ApiToken."""
    __tablename__ = "oauth_refresh_tokens"
    id: Optional[int] = Field(default=None, primary_key=True)
    token_hash: str = Field(index=True, unique=True, max_length=64)
    client_id: str = Field(index=True, max_length=64)
    user_id: Optional[str] = Field(default=None, sa_column=Column(PG_UUID(as_uuid=False), index=True, nullable=False))
    api_token_id: int = Field(index=True)
    family_id: str = Field(index=True, max_length=64)
    scopes: List[str] = Field(default_factory=list, sa_column=Column(JSON, nullable=False))
    expires_at: datetime
    revoked_at: Optional[datetime] = Field(default=None)
    replaced_by_id: Optional[int] = Field(default=None)
    created_at: datetime = Field(default_factory=datetime.utcnow)


class ApiTokenAudit(SQLModel, table=True):
    """Every write performed with an API token (who, which token, what, when)."""
    __tablename__ = "api_token_audit"
    id: Optional[int] = Field(default=None, primary_key=True)
    token_id: int = Field(index=True)
    user_id: Optional[str] = Field(default=None, sa_column=Column(PG_UUID(as_uuid=False), index=True, nullable=False))
    action: str
    detail: Optional[str] = Field(default=None)   # the scope used (e.g. write:accounts)
    summary: Optional[str] = Field(default=None)  # what changed, in plain words (set by the handler)
    note: Optional[str] = Field(default=None, max_length=140)  # the AI's "why" (X-Korex-Note header)
    created_at: datetime = Field(default_factory=datetime.utcnow)


class SyncState(SQLModel, table=True):
    """When the user's bank data was last synced (one row per user). Written only
    by POST /api/sync/mark; GET /api/sync/status never invents a time."""
    __tablename__ = "sync_state"
    id: Optional[int] = Field(default=None, primary_key=True)
    user_id: Optional[str] = Field(default=None, sa_column=Column(PG_UUID(as_uuid=False), index=True, nullable=False, unique=True))
    last_sync_at: Optional[datetime] = Field(default=None)   # UTC, naive
    last_source: Optional[str] = Field(default=None, max_length=40)


class RecurringSubscription(SQLModel, table=True):
    """A recurring charge the user pays (Netflix, gym…). Not to be confused with
    `Subscription` (the user's KoreX plan). Cancelling is soft (status), so the
    history shows what the user no longer pays."""
    __tablename__ = "recurring_subscriptions"
    id: Optional[int] = Field(default=None, primary_key=True)
    user_id: Optional[str] = Field(default=None, sa_column=Column(PG_UUID(as_uuid=False), index=True, nullable=False))
    name: str = Field(max_length=80)
    amount: Decimal = Field(max_digits=14, decimal_places=2)
    frequency: str = Field(default="monthly", max_length=10)  # monthly | annual | weekly
    next_charge_date: Optional[str] = Field(default=None, max_length=10)  # YYYY-MM-DD
    account_id: Optional[int] = Field(default=None)
    logo_url: Optional[str] = Field(default=None, sa_column=Column(Text, nullable=True))
    status: str = Field(default="active", max_length=10)  # active | cancelled
    created_at: datetime = Field(default_factory=datetime.utcnow)
    # Auto-sync (autosync.py): the date of the last charge detected in the bank, and the day the
    # expected charge went missing past its grace («¿sigue viva?»). Never cancels or deletes.
    last_charge_date: Optional[str] = Field(default=None, max_length=10)  # YYYY-MM-DD
    alive_check_at: Optional[str] = Field(default=None, max_length=10)    # YYYY-MM-DD, None = fine


class PlaidItem(SQLModel, table=True):
    """One bank connection (Plaid Item) of ONE user. The access token is stored only encrypted
    (Fernet, key in PLAID_TOKEN_KEY) and never leaves autosync.py: no API response, log or audit
    carries it. Replaces the process-global token that Mission 20 (H-01) removed."""
    __tablename__ = "plaid_items"
    id: Optional[int] = Field(default=None, primary_key=True)
    user_id: Optional[str] = Field(default=None, sa_column=Column(PG_UUID(as_uuid=False), index=True, nullable=False))
    item_id: str = Field(sa_column=Column(String(128), nullable=False, unique=True, index=True))
    access_token_enc: str = Field(sa_column=Column(Text, nullable=False))
    institution_name: Optional[str] = Field(default=None, max_length=80)
    cursor: Optional[str] = Field(default=None, sa_column=Column(Text, nullable=True))  # /transactions/sync
    status: str = Field(default="active", max_length=16)  # active | login_required | error | revoked
    last_error: Optional[str] = Field(default=None, max_length=64)  # Plaid error code only
    # The Item's accounts as last seen (id, name, mask, type, subtype): lets the owner map them
    accounts_snapshot: List[dict] = Field(default_factory=list, sa_column=Column(JSON, nullable=False))
    created_at: datetime = Field(default_factory=datetime.utcnow)
    updated_at: datetime = Field(default_factory=datetime.utcnow)
    last_synced_at: Optional[datetime] = Field(default=None)


class PlaidSyncRun(SQLModel, table=True):
    """One auto-sync batch of one user: (user, local day, tanda) is unique, so a restart resumes
    the same row instead of running the batch twice. counts = what changed + Plaid calls made;
    errors = [{item, code, attempts}] (never a token)."""
    __tablename__ = "plaid_sync_runs"
    __table_args__ = (UniqueConstraint("user_id", "local_date", "tanda", name="uq_plaid_sync_runs_batch"),)
    id: Optional[int] = Field(default=None, primary_key=True)
    user_id: Optional[str] = Field(default=None, sa_column=Column(PG_UUID(as_uuid=False), index=True, nullable=False))
    local_date: date
    tanda: str = Field(max_length=8)  # 07:00 | 17:15 | manual
    status: str = Field(default="running", max_length=12)  # running | ok | partial | error
    started_at: datetime = Field(default_factory=datetime.utcnow)
    finished_at: Optional[datetime] = Field(default=None)
    counts: dict = Field(default_factory=dict, sa_column=Column(JSON, nullable=False))
    errors: List[dict] = Field(default_factory=list, sa_column=Column(JSON, nullable=False))


class WebAuthnCredential(SQLModel, table=True):
    """A platform authenticator (fingerprint/face) registered for the local app
    lock. Public key only: the private key never leaves the device."""
    __tablename__ = "webauthn_credentials"
    id: Optional[int] = Field(default=None, primary_key=True)
    user_id: Optional[str] = Field(default=None, sa_column=Column(PG_UUID(as_uuid=False), index=True, nullable=False))
    credential_id: str = Field(max_length=512, unique=True, index=True)  # base64url
    public_key: str = Field(sa_column=Column(Text, nullable=False))      # base64url COSE key
    sign_count: int = Field(default=0)
    created_at: datetime = Field(default_factory=datetime.utcnow)


class WebAuthnChallenge(SQLModel, table=True):
    """One pending challenge per user and purpose, consumed on verify (works across workers)."""
    __tablename__ = "webauthn_challenges"
    id: Optional[int] = Field(default=None, primary_key=True)
    user_id: Optional[str] = Field(default=None, sa_column=Column(PG_UUID(as_uuid=False), index=True, nullable=False))
    purpose: str = Field(max_length=10)  # "register" | "auth"
    challenge: str = Field(max_length=128)  # base64url
    expires_at: datetime


class CoachProfile(SQLModel, table=True):
    """How the user's own AI (via MCP) coaches them: tone, the name the user gave
    it, and payday weekday (weekly review). One row per user, created on first read."""
    __tablename__ = "coach_profiles"
    id: Optional[int] = Field(default=None, primary_key=True)
    user_id: Optional[str] = Field(default=None, sa_column=Column(PG_UUID(as_uuid=False), index=True, nullable=False, unique=True))
    tone: str = Field(default="calido", max_length=10)          # calido | directo | pesado
    ai_name: Optional[str] = Field(default=None, max_length=40)
    payday_weekday: Optional[int] = Field(default=None)         # 0=lunes … 6=domingo
    ranking_opt_in: bool = Field(default=False)
    ranking_alias: Optional[str] = Field(default=None, max_length=40)
    updated_at: datetime = Field(default_factory=datetime.utcnow)


class Goal(SQLModel, table=True):
    """Metas: the user's own savings goals (the house goal lives in house_goals, not here)."""
    __tablename__ = "goals"
    id: Optional[int] = Field(default=None, primary_key=True)
    user_id: Optional[str] = Field(default=None, sa_column=Column(PG_UUID(as_uuid=False), index=True, nullable=False))
    name: str = Field(max_length=80)
    target_amount: Decimal = Field(max_digits=14, decimal_places=2)
    saved_amount: Decimal = Field(default=0, max_digits=14, decimal_places=2)
    monthly_saving: Optional[Decimal] = Field(default=None, max_digits=14, decimal_places=2)
    deadline: Optional[date] = None
    created_at: datetime = Field(default_factory=datetime.utcnow)
    updated_at: datetime = Field(default_factory=datetime.utcnow)


class HouseGoal(SQLModel, table=True):
    """Modo Compra de Casa: the user's down-payment goal (one per user)."""
    __tablename__ = "house_goals"
    id: Optional[int] = Field(default=None, primary_key=True)
    user_id: Optional[str] = Field(default=None, sa_column=Column(PG_UUID(as_uuid=False), index=True, nullable=False, unique=True))
    target_total: Decimal = Field(max_digits=14, decimal_places=2)
    home_price: Decimal = Field(max_digits=14, decimal_places=2)
    down_pct: Decimal = Field(default=Decimal("3.5"), max_digits=5, decimal_places=2)
    closing_pct: Decimal = Field(default=Decimal("3.0"), max_digits=5, decimal_places=2)
    saved_amount: Decimal = Field(default=0, max_digits=14, decimal_places=2)
    monthly_saving: Optional[Decimal] = Field(default=None, max_digits=14, decimal_places=2)
    created_at: datetime = Field(default_factory=datetime.utcnow)
    updated_at: datetime = Field(default_factory=datetime.utcnow)


class CutHistory(SQLModel, table=True):
    """What balance each debt reported at each statement cut. Base of the
    Corte en Cero ritual. One row per (account, cut_date): re-recording updates it."""
    __tablename__ = "cut_history"
    __table_args__ = (UniqueConstraint("account_id", "cut_date", name="uq_cut_history_account_date"),)
    id: Optional[int] = Field(default=None, primary_key=True)
    user_id: Optional[str] = Field(default=None, sa_column=Column(PG_UUID(as_uuid=False), index=True, nullable=False))
    account_id: int = Field(foreign_key="accounts.id", index=True)
    cut_date: date
    reported_balance: Decimal = Field(default=0, max_digits=14, decimal_places=2)
    was_zero: bool = Field(default=False)
    source: str = Field(default="manual", max_length=12)  # operador-ia | manual
    # The statement's own minimum and its due date (Fase B, safety): the mission never
    # sets aside less than this for the current cycle. None = not loaded.
    statement_minimum: Optional[Decimal] = Field(default=None, max_digits=14, decimal_places=2)
    statement_due_date: Optional[date] = Field(default=None)
    created_at: datetime = Field(default_factory=datetime.utcnow)


class EngagementPoint(SQLModel, table=True):
    """Points ONLY for habits that help (check-in, payment recorded, $0 cut) —
    never for spending or amounts. Unique per (user, date, action, ref)."""
    __tablename__ = "engagement_points"
    __table_args__ = (UniqueConstraint("user_id", "date", "action", "ref", name="uq_engagement_points"),)
    id: Optional[int] = Field(default=None, primary_key=True)
    user_id: Optional[str] = Field(default=None, sa_column=Column(PG_UUID(as_uuid=False), index=True, nullable=False))
    date: date
    action: str = Field(max_length=10)  # checkin | payment | cut_zero
    points: int
    ref: str = Field(default="", max_length=40)


class LeagueWeek(SQLModel, table=True):
    """A user's league for one ISO week (week_start = Monday). Assigned lazily."""
    __tablename__ = "league_weeks"
    __table_args__ = (UniqueConstraint("week_start", "user_id", name="uq_league_weeks_user"),)
    id: Optional[int] = Field(default=None, primary_key=True)
    user_id: Optional[str] = Field(default=None, sa_column=Column(PG_UUID(as_uuid=False), index=True, nullable=False))
    week_start: date = Field(index=True)
    tier: str = Field(default="bronce", max_length=10)  # bronce | plata | oro | diamante
    cohort: int = Field(default=1)
    points: int = Field(default=0)


class AccessCode(SQLModel, table=True):
    """Redeemable access code. Only the HMAC of the code is stored; the plain text
    is shown once at creation. kind: founder (permanent) | months (gift)."""
    __tablename__ = "access_codes"
    id: Optional[int] = Field(default=None, primary_key=True)
    code_hmac: str = Field(max_length=64, sa_column_kwargs={"unique": True})
    prefix: str = Field(max_length=16)  # e.g. "KX-FND-AB3" — enough to recognise it in the admin list
    kind: str = Field(max_length=10)
    months: Optional[int] = Field(default=None)
    plan: str = Field(max_length=20)
    max_uses: int = Field(default=1)
    uses_count: int = Field(default=0)
    expires_at: Optional[datetime] = Field(default=None)
    created_by: Optional[str] = Field(default=None, sa_column=Column(PG_UUID(as_uuid=False), nullable=False))
    revoked_at: Optional[datetime] = Field(default=None)
    created_at: datetime = Field(default_factory=datetime.utcnow)


class AccessGrant(SQLModel, table=True):
    """Entitlement granted by a code, independent from the store-charged subscriptions
    row (which webhooks overwrite). ends_at None = permanent."""
    __tablename__ = "access_grants"
    __table_args__ = (UniqueConstraint("code_id", "user_id", name="uq_access_grant_code_user"),)
    id: Optional[int] = Field(default=None, primary_key=True)
    user_id: Optional[str] = Field(default=None, sa_column=Column(PG_UUID(as_uuid=False), index=True, nullable=False))
    plan: str = Field(max_length=20)
    starts_at: datetime
    ends_at: Optional[datetime] = Field(default=None)
    code_id: int = Field(foreign_key="access_codes.id")


class Commitment(SQLModel, table=True):
    """A one-time dated commitment (e.g. 'Psicólogo $1,100 · 2026-12-30').
    Enters dated_cashflow as kind='compromiso' so it reserves cash in mission,
    GPS, calendar and push from a single source.  DELETE is soft (status →
    cancelled); a fulfilled commitment stops reserving."""
    __tablename__ = "commitments"
    id: Optional[int] = Field(default=None, primary_key=True)
    user_id: Optional[str] = Field(default=None, sa_column=Column(PG_UUID(as_uuid=False), index=True, nullable=False))
    name: str = Field(max_length=120)
    amount: Decimal = Field(max_digits=14, decimal_places=2)
    due_date: date                                       # the single date this commitment is due
    account_id: Optional[int] = Field(default=None)      # source account (optional)
    note: Optional[str] = Field(default=None, sa_column=Column(Text, nullable=True))
    status: str = Field(default="pending", max_length=12) # pending | fulfilled | cancelled
    matched_transaction_id: Optional[int] = Field(default=None)  # auto-match closes the cycle
    created_at: datetime = Field(default_factory=datetime.utcnow)
    updated_at: datetime = Field(default_factory=datetime.utcnow)

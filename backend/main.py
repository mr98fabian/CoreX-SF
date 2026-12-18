"""
KoreX Financial System — API Entrypoint (Slim)
All routes live in backend/routers/. This file handles:
  - FastAPI app creation & CORS
  - Startup lifecycle (DB tables + seed data)
  - Health check
  - Global error handling
  - Router registration
"""
import os, uuid, time, logging, traceback
from fastapi import Depends, FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from slowapi import _rate_limit_exceeded_handler
from slowapi.errors import RateLimitExceeded

from database import begin_request_db, end_request_db, create_db_and_tables, seed_data
from exceptions import KoreXError

# ── Logging ──────────────────────────────────────────────────
logging.basicConfig(level=logging.INFO, format="%(asctime)s [%(levelname)s] %(name)s: %(message)s")
logger = logging.getLogger("korex")

# ── CORS ─────────────────────────────────────────────────────
FRONTEND_URL = os.getenv("FRONTEND_URL", "https://korexf.com")
ALLOWED_ORIGINS = [
    "http://localhost:5173", "http://localhost:5174", "http://localhost:3000",
    "http://localhost", "https://localhost", "capacitor://localhost",
    "https://korexf.com", "https://www.korexf.com", FRONTEND_URL,
]

ENVIRONMENT = os.getenv("ENVIRONMENT", "production")
IS_DEV = ENVIRONMENT == "development"

# ── Rate Limiter ─────────────────────────────────────────────
# One limiter for the whole app (rate_limit.py): key = user, else the real client IP behind our
# proxies. enforce_default_limit applies default_limits to every route without its own limit.
from rate_limit import enforce_default_limit, limiter  # noqa: E402

app = FastAPI(
    title="KoreX Financial System", version="2.0.0",
    docs_url="/docs" if IS_DEV else None,
    redoc_url="/redoc" if IS_DEV else None,
    openapi_url="/openapi.json" if IS_DEV else None,
    dependencies=[Depends(enforce_default_limit)],
)
app.state.limiter = limiter
app.add_exception_handler(RateLimitExceeded, _rate_limit_exceeded_handler)

app.add_middleware(
    CORSMiddleware, allow_origins=ALLOWED_ORIGINS, allow_credentials=True,
    allow_methods=["GET","POST","PUT","PATCH","DELETE","OPTIONS"],
    allow_headers=["Authorization","Content-Type","Accept","Origin","X-Requested-With"],
    expose_headers=["X-Process-Time", "X-Request-Id"], max_age=600,
)

# ── Security Headers Middleware ──────────────────────────────
@app.middleware("http")
async def add_security_headers(request: Request, call_next):
    response = await call_next(request)
    response.headers.update({
        "X-Content-Type-Options": "nosniff",
        "X-Frame-Options": "DENY",
        "Referrer-Policy": "strict-origin-when-cross-origin",
        "Permissions-Policy": "camera=(), microphone=(), geolocation=()",
    })
    if not IS_DEV:
        response.headers["Content-Security-Policy"] = (
            "default-src 'self'; "
            "script-src 'self' 'unsafe-inline' 'unsafe-eval' https://cdn.jsdelivr.net https://js.stripe.com; "
            "style-src 'self' 'unsafe-inline' https://fonts.googleapis.com; "
            "font-src 'self' https://fonts.gstatic.com; "
            "img-src 'self' data: https:; "
            "connect-src 'self' https://*.supabase.co https://api.stripe.com https://*.plaid.com; "
            "frame-src https://checkout.stripe.com https://js.stripe.com https://cdn.plaid.com;"
        )
    return response

# ── Request ID + Process Time Middleware ─────────────────────
@app.middleware("http")
async def one_db_session_per_request(request: Request, call_next):
    """Installs the per-request DB session holder (see database.request_session)."""
    token = begin_request_db()
    try:
        return await call_next(request)
    finally:
        end_request_db(token)


@app.middleware("http")
async def add_request_id(request: Request, call_next):
    request_id = str(uuid.uuid4())[:8]
    request.state.request_id = request_id
    start = time.perf_counter()
    logger.info(f"[{request_id}] {request.method} {request.url.path}")
    response = await call_next(request)
    elapsed_ms = round((time.perf_counter() - start) * 1000, 1)
    response.headers["X-Request-ID"] = request_id
    response.headers["X-Process-Time"] = f"{elapsed_ms}ms"
    return response

# ── Exception Handlers ───────────────────────────────────────
@app.exception_handler(KoreXError)
async def korex_error_handler(request: Request, exc: KoreXError):
    request_id = getattr(request.state, "request_id", "unknown")
    logger.warning(f"[{request_id}] {exc.error_code}: {exc.message} | details={exc.details}")
    return JSONResponse(
        status_code=exc.status_code,
        content={"error": exc.error_code, "message": exc.message,
                 "details": exc.details, "request_id": request_id},
    )

@app.exception_handler(Exception)
async def global_exception_handler(request: Request, exc: Exception):
    request_id = getattr(request.state, "request_id", "unknown")
    logger.error(f"[{request_id}] Unhandled error on {request.method} {request.url.path}: "
                 f"{type(exc).__name__}: {exc}\n{traceback.format_exc()}")
    return JSONResponse(
        status_code=500,
        content={"error": "INTERNAL_ERROR", "message": "Something went wrong. Please try again.",
                 "request_id": request_id},
    )

# ── Startup ──────────────────────────────────────────────────
@app.on_event("startup")
def on_startup():
    create_db_and_tables()
    seed_data()
    logger.info("✅ KoreX API ready — tables verified, seed data loaded.")

# Google Play RTDN: warm Google's cert cache so the first push doesn't fetch it (only when RTDN is set up)
@app.on_event("startup")
async def preload_google_certs():
    import asyncio
    import os
    if os.getenv("GOOGLE_RTDN_AUDIENCE", "").strip():
        from routers import google_play
        app.state.jwks_task = asyncio.create_task(google_play.preload_jwks())

# ── Health Check ─────────────────────────────────────────────
@app.get("/health")
@limiter.exempt
def health():
    return {"status": "ok"}

# ── Register Routers ─────────────────────────────────────────
ROUTERS = ["accounts", "cashflow", "dashboard", "strategy", "transactions",
           "demo", "analytics", "subscriptions", "google_play", "apple_iap", "settings_api", "public", "tokens", "sync", "recurring", "webauthn_lock", "coach", "house", "goals", "cuts", "engagement", "codes", "admin", "calendar", "oauth", "account", "push", "autosync", "commitments"]
for mod in ROUTERS:
    app.include_router(__import__(f"routers.{mod}", fromlist=["router"]).router)

# ── Remote MCP (Streamable HTTP + OAuth) ─────────────────────
# /mcp answers 503 until MCP_REMOTE_ENABLED is set (see mcp_remote.py, routers/oauth.py)
import mcp_remote  # noqa: E402
mcp_remote.mount(app)


# ── Notices (push_engine.py + email_engine.py): hourly, only when a channel is configured ──
@app.on_event("startup")
async def start_push_loop():
    import asyncio
    import email_engine
    import push_engine
    channels = [n for n, on in (("push", push_engine.configured()),
                                ("email-dry-run" if email_engine.dry_run() else "email", email_engine.active())) if on]
    if channels:
        app.state.push_task = asyncio.create_task(push_engine.loop())
        logger.info(f"Notices: hourly loop started ({', '.join(channels)})")
    else:
        logger.info("Notices: neither FIREBASE_SERVICE_ACCOUNT_JSON nor RESEND_API_KEY+EMAIL_FROM set, nothing will be sent")


# ── Auto-sync Plaid (autosync.py): the 07:00 / 17:15 batches, only when fully configured ──
@app.on_event("startup")
async def start_autosync_loop():
    import asyncio
    import autosync
    if autosync.configured():
        from plaid_gateway import environment
        app.state.autosync_task = asyncio.create_task(autosync.loop())
        logger.info(f"Auto-sync Plaid: loop started (Plaid {environment()})")
    elif autosync.flag_on():
        logger.warning("Auto-sync Plaid: AUTOSYNC_PLAID_ENABLED is set but Plaid credentials or "
                       "PLAID_TOKEN_KEY are missing/invalid; the loop stays off")
    else:
        logger.info("Auto-sync Plaid: off (AUTOSYNC_PLAID_ENABLED not set); the operator's sync is the only one")

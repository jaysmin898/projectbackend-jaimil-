from contextlib import asynccontextmanager

from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse

from config.database import connect_db, close_db
from config.settings import get_settings

# ── Routers ───────────────────────────────────────────────────────
from routers.auth_router import router as auth_router
from routers.user_router import router as user_router
from routers.trainer_router import router as trainer_router
from routers.workout_router import router as workout_router
from routers.diet_plan_router import router as diet_plan_router
from routers.feedback_router import router as feedback_router
from routers.analytics_router import router as analytics_router
from routers.settings_router import router as settings_router
from routers.dashboard_router import router as dashboard_router

settings = get_settings()


import asyncio

# ── Lifespan (startup / shutdown) ─────────────────────────────────
@asynccontextmanager
async def lifespan(app: FastAPI):
    await connect_db()
    await _ensure_indexes()
    try:
        yield
    except asyncio.CancelledError:
        pass
    finally:
        await close_db()


async def _ensure_indexes():
    """Create MongoDB indexes on startup for performance."""
    from config.database import get_database
    db = get_database()

    # users collection
    await db["users"].create_index("email", unique=True)
    await db["users"].create_index("role")
    await db["users"].create_index("trainer_id")
    await db["users"].create_index("status")

    # workouts collection
    await db["workouts"].create_index("trainer_id")

    # diet_plans collection
    await db["diet_plans"].create_index("trainer_id")

    # feedback collection
    await db["feedback"].create_index("user_id")
    await db["feedback"].create_index([("date", -1)])

    print("[DB] MongoDB indexes ensured ✓")


# ── App factory ───────────────────────────────────────────────────
app = FastAPI(
    title=settings.app_name,
    version=settings.app_version,
    description=(
        "## FitPeak REST API\n\n"
        "Backend for the FitPeak fitness SaaS platform.\n\n"
        "### Roles\n"
        "- **user** – regular fitness member\n"
        "- **trainer** – certified trainer managing clients\n"
        "- **admin** – platform administrator\n\n"
        "### Auth\n"
        "All protected routes require `Authorization: Bearer <token>`."
    ),
    docs_url="/docs",
    redoc_url="/redoc",
    lifespan=lifespan,
)

# ── CORS ───────────────────────────────────────────────────────────
app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.allowed_origins_list,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


# ── Global exception handler ──────────────────────────────────────
@app.exception_handler(Exception)
async def global_exception_handler(request: Request, exc: Exception):
    return JSONResponse(
        status_code=500,
        content={"detail": "Internal server error", "error": str(exc)},
    )


# ── Register all routers under /api/v1 ────────────────────────────
PREFIX = "/api/v1"

app.include_router(auth_router,      prefix=PREFIX)
app.include_router(user_router,      prefix=PREFIX)
app.include_router(trainer_router,   prefix=PREFIX)
app.include_router(workout_router,   prefix=PREFIX)
app.include_router(diet_plan_router, prefix=PREFIX)
app.include_router(feedback_router,  prefix=PREFIX)
app.include_router(analytics_router, prefix=PREFIX)
app.include_router(settings_router,  prefix=PREFIX)
app.include_router(dashboard_router, prefix=PREFIX)


# ── Health check ──────────────────────────────────────────────────
@app.get("/health", tags=["Health"])
async def health():
    return {
        "status": "ok",
        "app": settings.app_name,
        "version": settings.app_version,
        "environment": settings.environment,
    }


@app.get("/", tags=["Health"])
async def root():
    return {
        "message": f"Welcome to {settings.app_name} API",
        "docs": "/docs",
        "health": "/health",
    }

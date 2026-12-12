"""CareWeave AI FastAPI Modular Monolith Entrypoint."""

from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.core.config import get_settings
from app.core.logging import get_logger
from app.routers import (
    appointments,
    auth,
    doctors,
    emergency,
    healthcare,
    notifications,
    orchestrator,
    records,
    reporting,
    users,
)
from app.services.seed_service import seed_initial_data

settings = get_settings()
logger = get_logger(__name__)


@asynccontextmanager
async def lifespan(_app: FastAPI):
    logger.info(
        "Starting CareWeave AI backend",
        extra={
            "extra_fields": {
                "db_provider": settings.database_provider,
                "storage_provider": settings.storage_provider,
                "env": settings.app_env,
            }
        },
    )
    seed_initial_data()
    yield


app = FastAPI(
    title=settings.app_name,
    version="2.0.0",
    description="CareWeave AI – An Intelligent Multi-Domain Healthcare Coordination System (Supabase + FastAPI + LangGraph + Groq)",
    lifespan=lifespan,
)

cors_allow_origins = list(
    dict.fromkeys(
        [*settings.cors_origins_list, "https://careweave-1.onrender.com"]
    )
)

logger.info(
    "Configured CORS origins",
    extra={"extra_fields": {"cors_origins": cors_allow_origins}},
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=cors_allow_origins,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

API_PREFIX = "/api/v1"
app.include_router(auth.router, prefix=API_PREFIX)
app.include_router(users.router, prefix=API_PREFIX)
app.include_router(healthcare.router, prefix=API_PREFIX)
app.include_router(records.router, prefix=API_PREFIX)
app.include_router(doctors.router, prefix=API_PREFIX)
app.include_router(appointments.router, prefix=API_PREFIX)
app.include_router(emergency.router, prefix=API_PREFIX)
app.include_router(reporting.router, prefix=API_PREFIX)
app.include_router(orchestrator.router, prefix=API_PREFIX)
app.include_router(notifications.router, prefix=API_PREFIX)


@app.get("/health", tags=["System"])
def health_check():
    return {
        "status": "healthy",
        "service": settings.app_name,
        "providers": {
            "database": settings.database_provider,
            "storage": settings.storage_provider,
        },
        "groq_configured": bool(settings.groq_api_key.strip()),
    }

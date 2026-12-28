"""
WorkIndex
FastAPI Application Entry Point
"""

import logging

from contextlib import asynccontextmanager

from fastapi import FastAPI, HTTPException
from app.api.routes.filters import router as filters_router
from fastapi.middleware.cors import CORSMiddleware
from app.api.routes.dashboard import router as dashboard_router
from app.api.routes.roles import router as roles_router
from app.api.routes.skills import router as skills_router
from app.api.routes.salary import router as salary_router
from app.api.routes.locations import router as locations_router
from app.api.routes.companies import router as companies_router
from app.api.routes.career import router as career_router
from app.api.routes.jobs import router as jobs_router
from app.api.routes.insights import router as insights_router
from app.api.routes.reports import router as reports_router

from sqlalchemy import text
from sqlalchemy.exc import SQLAlchemyError

from app.database.connection import engine



# =====================================================
# APPLICATION CONFIGURATION
# =====================================================

APP_NAME = "WorkIndex"

APP_VERSION = "1.0.0"

API_PREFIX = "/api/v1"

logger = logging.getLogger(__name__)


# =====================================================
# APPLICATION LIFECYCLE
# =====================================================

@asynccontextmanager
async def lifespan(app: FastAPI):

    logger.info("WorkIndex API started.")

    try:
        yield

    finally:
        engine.dispose()

        logger.info("Database connection pool closed.")


# =====================================================
# FASTAPI INITIALIZATION
# =====================================================

app = FastAPI(

    title=APP_NAME,

    version=APP_VERSION,

    description=(
        "Indian technology job-market analytics platform "
        "for recruitment intelligence, fresher opportunities, "
        "skill demand, salary benchmarking and career insights."
    ),

    docs_url="/docs",

    redoc_url="/redoc",

    openapi_url="/openapi.json",

    lifespan=lifespan

)


# =====================================================
# CORS CONFIGURATION
# =====================================================

app.add_middleware(

    CORSMiddleware,

    allow_origins=[
        "http://localhost:5173",
        "http://127.0.0.1:5173"
    ],

    allow_credentials=False,

    allow_methods=["GET", "POST", "OPTIONS"],

    allow_headers=["Content-Type", "Accept"]

)


# =====================================================
# ROOT ENDPOINT
# =====================================================

@app.get("/", tags=["System"])

def root():

    return {

        "application": APP_NAME,

        "version": APP_VERSION,

        "status": "running",

        "documentation": "/docs",

        "health_check": f"{API_PREFIX}/health"

    }


# =====================================================
# DATABASE HEALTH CHECK
# =====================================================

@app.get(f"{API_PREFIX}/health", tags=["System"])

def health_check():

    try:

        with engine.connect() as connection:

            connection.execute(
                text("SELECT 1")
            ).scalar_one()

        return {

            "application": APP_NAME,

            "version": APP_VERSION,

            "status": "healthy",

            "database": "connected"

        }

    except SQLAlchemyError as error:

        logger.warning(
            "Database health check failed: %s",
            type(error).__name__
        )

        raise HTTPException(

            status_code=503,

            detail={
                "status": "unhealthy",
                "database": "unavailable"
            }

        )# =====================================================
# API ROUTER REGISTRATION
# =====================================================

app.include_router(

    dashboard_router,

    prefix=API_PREFIX

)
app.include_router(

    filters_router,

    prefix=API_PREFIX

)
app.include_router(

    roles_router,

    prefix=API_PREFIX

)
app.include_router(

    skills_router,

    prefix=API_PREFIX

)
app.include_router(
    salary_router,
    prefix=API_PREFIX
)

app.include_router(
    locations_router,
    prefix=API_PREFIX
)

app.include_router(
    companies_router,
    prefix=API_PREFIX
)
app.include_router(
    career_router,
    prefix=API_PREFIX
)
app.include_router(
    jobs_router,
    prefix=API_PREFIX
)
app.include_router(
    insights_router,
    prefix=API_PREFIX
)
app.include_router(
    reports_router,
    prefix=API_PREFIX
)

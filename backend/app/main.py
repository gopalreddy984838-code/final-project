
import logging
import time
import uuid

from contextlib import asynccontextmanager

from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware

from app.core.config import get_settings
from app.core.logging import configure_logging
from app.core.observability import (
    initialize_observability,
    observe_span,
    shutdown_observability,
)

# --------------------------------------------------
# INITIALIZATION
# --------------------------------------------------

configure_logging()

logger = logging.getLogger(__name__)

settings = get_settings()


# --------------------------------------------------
# APPLICATION LIFESPAN
# --------------------------------------------------

@asynccontextmanager
async def lifespan(app: FastAPI):

    logger.info("Starting Travel Planning AI")

    # Initialize optional telemetry safely
    initialize_observability()

    logger.info("Application startup completed")

    try:
        yield

    finally:
        logger.info("Application shutdown started")

        shutdown_observability()

        logger.info("Application shutdown completed")


# --------------------------------------------------
# FASTAPI APPLICATION
# --------------------------------------------------

app = FastAPI(
    title=settings.app_name,
    version="1.1.0",
    description="LangGraph multi-agent travel planning API",
    lifespan=lifespan,
)


# --------------------------------------------------
# CORS CONFIGURATION
# --------------------------------------------------

cors_origins = settings.cors_origin_list

logger.info("CORS allowed origins: %s", cors_origins)

app.add_middleware(
    CORSMiddleware,
    allow_origins=cors_origins,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
    expose_headers=["x-request-id"],
)


# --------------------------------------------------
# REQUEST TELEMETRY MIDDLEWARE
# --------------------------------------------------

@app.middleware("http")
async def request_telemetry(request: Request, call_next):

    request_id = request.headers.get(
        "x-request-id",
        str(uuid.uuid4()),
    )

    start = time.perf_counter()

    with observe_span(
        "http.request",
        metadata={
            "http.method": request.method,
            "http.route": request.url.path,
            "request_id": request_id,
        },
    ):
        try:
            response = await call_next(request)

            response.headers["x-request-id"] = request_id

            duration_ms = round(
                (time.perf_counter() - start) * 1000,
                2,
            )

            logger.info(
                "request completed",
                extra={
                    "request_id": request_id,
                    "status_code": response.status_code,
                    "duration_ms": duration_ms,
                },
            )

            return response

        except Exception:
            logger.exception(
                "request failed",
                extra={"request_id": request_id},
            )
            raise


# --------------------------------------------------
# API ROUTES
# --------------------------------------------------

from app.api.routes import health, travel

app.include_router(
    health.router,
    prefix=settings.api_prefix,
)

app.include_router(
    travel.router,
    prefix=settings.api_prefix,
)


# --------------------------------------------------
# STARTUP INFORMATION
# --------------------------------------------------

logger.info(
    "Application initialized successfully: %s",
    settings.app_name,
)

logger.info(
    "API prefix: %s",
    settings.api_prefix,
)

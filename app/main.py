from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from contextlib import asynccontextmanager
from app.core.config import settings
from app.core.qdrant import qdrant_storage
from app.core.database import engine, Base
from app.api.v1.router import api_router
from app.middleware.security import SecurityHeadersMiddleware
from app.middleware.rate_limit import RateLimiterMiddleware
from app.middleware.correlation import CorrelationIdMiddleware
from app.core.logging_config import configure_logging
# Import models to ensure they register with Base.metadata before creation
import app.models  
import logging

configure_logging("INFO")
logger = logging.getLogger("nagardrishti")

@asynccontextmanager
async def lifespan(app: FastAPI):
    # Startup Sequence
    logger.info("Initializing system infrastructure...")
    qdrant_storage.init_collection()
    
    # Automatically create database tables if database is reachable
    try:
        async with engine.begin() as conn:
            await conn.run_sync(Base.metadata.create_all)
        logger.info("PostgreSQL tables synchronized.")
    except Exception as e:
        logger.warning(f"Database connection could not be established during startup: {e}. Services will report database as unavailable until connected.")
    
    yield
    
    # Shutdown Sequence
    logger.info("Shutting down infrastructure connections...")
    await engine.dispose()

app = FastAPI(
    title=settings.PROJECT_NAME,
    openapi_url="/api/v1/openapi.json",
    lifespan=lifespan
)

# Apply Correlation ID middleware first to trace log lines early
app.add_middleware(CorrelationIdMiddleware)

# Apply Security Header middleware second
app.add_middleware(SecurityHeadersMiddleware)

# Apply Rate Limiter middleware (100 requests per 60 seconds)
app.add_middleware(RateLimiterMiddleware, limit=100, window_seconds=60)

# Configure CORS middleware dynamically based on settings
if settings.CORS_ORIGINS and "*" in settings.CORS_ORIGINS:
    app.add_middleware(
        CORSMiddleware,
        allow_origins=["*"],
        allow_credentials=False,
        allow_methods=["*"],
        allow_headers=["*"],
    )
else:
    app.add_middleware(
        CORSMiddleware,
        allow_origins=settings.CORS_ORIGINS or [],
        allow_credentials=True,
        allow_methods=["*"],
        allow_headers=["*"],
    )

app.include_router(api_router, prefix="/api/v1")
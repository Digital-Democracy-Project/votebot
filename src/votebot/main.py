"""FastAPI application entry point for VoteBot.

VoteBot is a chat/RAG service. Sync/ingestion is handled by ddp-sync.
"""

import asyncio
import os
from contextlib import asynccontextmanager, suppress
from pathlib import Path

import structlog
import uvicorn
from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse

from votebot.api.middleware.logging import LoggingMiddleware
from votebot.api.routes import (
    cache_admin_router,
    chat_router,
    content_router,
    features_router,
    health_router,
    usage_summary_router,
    websocket_router,
)
from votebot.api.schemas.common import ErrorResponse
from votebot.config import get_settings
from votebot.services.openstates_client import check_openstates_config
from votebot.utils.logging import setup_logging

# Clear settings cache to ensure fresh env vars on reload
get_settings.cache_clear()
settings = get_settings()
logger = structlog.get_logger()


def check_query_log_dir() -> bool:
    """Say so at startup when query logs cannot be written.

    Logging failures are swallowed on purpose (a log must never break an answer), so a log directory
    the app user cannot write (a bind mount created as root, say) would otherwise go unnoticed until
    someone looks for logs that were never written. Returns whether the directory is writable.
    """
    if not settings.query_log_enabled:
        return True
    log_dir = Path(settings.query_log_dir)
    try:
        log_dir.mkdir(parents=True, exist_ok=True)
        probe = log_dir / f".write-test-{os.getpid()}"
        probe.write_text("")
        probe.unlink()
        return True
    except OSError as e:
        logger.error(
            "Query log directory is NOT writable: query logging will silently fail. "
            "Create it owned by the user the app runs as (uid 1000 in the image)",
            query_log_dir=str(log_dir),
            error=str(e),
        )
        return False


@asynccontextmanager
async def lifespan(app: FastAPI):
    """Startup: connect Redis + start button-cache subscriber. Shutdown: reverse."""
    setup_logging(settings.log_level)
    check_openstates_config(settings)  # OpenStates only from the DDP replica: no root or credential, no start

    # Connect Redis (used for Slack thread mapping, pub/sub, button cache)
    from votebot.services.redis_store import get_redis_store
    redis_store = get_redis_store()
    await redis_store.connect()

    # Button cache: reconcile any cache entries that became stale while the
    # service was down (covers missed pub/sub events), then start the live
    # invalidation subscriber. Both are no-ops when Redis is unavailable
    # or when quick_action_buttons_enabled is False — but we keep them
    # running regardless of the flag so flipping the flag at runtime via
    # env var + restart doesn't leave stale entries.
    from votebot.services.button_cache import (
        reconcile_on_startup,
        start_invalidate_subscriber,
    )
    try:
        await reconcile_on_startup(redis_store)
    except Exception:
        logger.warning("Button cache startup reconciliation failed", exc_info=True)
    try:
        await start_invalidate_subscriber(redis_store)
    except Exception:
        logger.warning("Button cache subscriber startup failed", exc_info=True)

    # The federal party roster is most of the roster downloads (123 of 125 on 2.0): fetch it now, in the background,
    # so no chat waits for it, and never let a failure here stop startup (VOTEBOT-48)
    try:
        from votebot.core.agent import _services_for

        _services_for(settings).bill_votes.warm_parties("us")
    except Exception:
        logger.warning("Party roster warm-up could not start", exc_info=True)

    if not settings.index_is_recognized:
        logger.warning(
            "PINECONE_INDEX_NAME is neither the legacy nor the canonical index; "
            "using legacy webflow_id retrieval",
            pinecone_index_name=settings.pinecone_index_name,
            canonical_pinecone_index_name=settings.canonical_pinecone_index_name,
        )

    check_query_log_dir()

    # Warm Pinecone and the embedding client in the background: the first chat after a deploy should not pay for the
    # index lookup and the first connections. Not awaited, so an unreachable service cannot delay or stop startup.
    from votebot.core.agent import warm_up_services

    warmup = asyncio.create_task(warm_up_services(settings))

    logger.info(
        "VoteBot started (chat-only mode)",
        version=settings.app_version,
        environment=settings.environment,
        pinecone_index_name=settings.pinecone_index_name,
        bill_filter_key=settings.bill_filter_key,
        quick_action_buttons_enabled=settings.quick_action_buttons_enabled,
    )

    try:
        yield
    finally:
        # however the app stops: cancel the warm-up if it is still running and wait for it, which also consumes
        # an exception it may have ended with (it should not have one: it never raises)
        warmup.cancel()
        with suppress(asyncio.CancelledError, Exception):
            await warmup

    from votebot.services.button_cache import stop_invalidate_subscriber
    try:
        await stop_invalidate_subscriber()
    except Exception:
        pass
    try:
        from votebot.core.agent import close_services

        await close_services(settings)
    except Exception:
        logger.warning("Closing the shared HTTP client failed", exc_info=True)
    await redis_store.disconnect()
    logger.info("VoteBot shutdown complete")


def create_app() -> FastAPI:
    """Create and configure the FastAPI application."""
    app = FastAPI(
        title=settings.app_name,
        description="High-performance, context-aware chat API for Digital Democracy Project",
        version=settings.app_version,
        docs_url="/docs" if settings.debug else None,
        redoc_url="/redoc" if settings.debug else None,
        openapi_url="/openapi.json" if settings.debug else None,
        lifespan=lifespan,
    )

    # Add CORS middleware
    app.add_middleware(
        CORSMiddleware,
        allow_origins=settings.allowed_origins,
        allow_credentials=True,
        allow_methods=["*"],
        allow_headers=["*"],
    )

    # Add custom logging middleware
    app.add_middleware(LoggingMiddleware)

    # Include routers
    app.include_router(health_router, prefix=settings.api_prefix)
    app.include_router(chat_router, prefix=settings.api_prefix)
    app.include_router(content_router, prefix=settings.api_prefix)
    app.include_router(features_router, prefix=settings.api_prefix)
    app.include_router(cache_admin_router, prefix=settings.api_prefix)
    app.include_router(usage_summary_router, prefix=settings.api_prefix)
    app.include_router(websocket_router)  # WebSocket at root level

    # Global exception handlers
    @app.exception_handler(Exception)
    async def global_exception_handler(request: Request, exc: Exception) -> JSONResponse:
        """Handle uncaught exceptions."""
        logger.exception(
            "Unhandled exception",
            path=request.url.path,
            method=request.method,
            error=str(exc),
        )
        return JSONResponse(
            status_code=500,
            content=ErrorResponse(
                error="internal_error",
                message="An unexpected error occurred",
                detail=str(exc) if settings.debug else None,
            ).model_dump(mode="json"),
        )

    @app.exception_handler(ValueError)
    async def value_error_handler(request: Request, exc: ValueError) -> JSONResponse:
        """Handle validation errors."""
        return JSONResponse(
            status_code=400,
            content=ErrorResponse(
                error="validation_error",
                message=str(exc),
            ).model_dump(mode="json"),
        )

    return app


# Create the app instance
app = create_app()


def run() -> None:
    """Run the application with Uvicorn."""
    uvicorn.run(
        "votebot.main:app",
        host="0.0.0.0",
        port=8000,
        reload=settings.debug,
        log_level=settings.log_level.lower(),
    )


if __name__ == "__main__":
    run()

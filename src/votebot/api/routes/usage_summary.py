"""Read-only usage summary for monitoring (VOTEBOT-125, docs/USAGE-SUMMARY.md). Off by default: 404 like a missing route."""

import secrets
from typing import Annotated

from fastapi import APIRouter, Header, HTTPException, Query, status

from votebot.config import get_settings
from votebot.services.usage_summary import DEFAULT_MINUTES, build_summary, usage_summary_active

router = APIRouter()


@router.get("/usage-summary")
async def usage_summary(
    minutes: Annotated[int, Query()] = DEFAULT_MINUTES,
    authorization: Annotated[str | None, Header()] = None,
) -> dict:
    settings = get_settings()
    if not usage_summary_active(settings):
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Not Found")
    scheme, _, token = (authorization or "").partition(" ")
    expected = settings.usage_summary_token.get_secret_value()
    # constant-time compare on bytes (a non-ascii token must not raise)
    if scheme.lower() != "bearer" or not secrets.compare_digest(token.encode(), expected.encode()):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid Bearer token",
            headers={"WWW-Authenticate": "Bearer"},
        )
    return await build_summary(minutes)

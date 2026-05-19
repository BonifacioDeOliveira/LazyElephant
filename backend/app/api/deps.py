"""Shared FastAPI dependencies.

A single process-wide ConnectionManager holds the connection to the database
under inspection. `db_conn` yields a pooled asyncpg connection and turns
connection failures into a clean 503 instead of a stack trace.
"""

from __future__ import annotations

from collections.abc import AsyncIterator

import asyncpg
from fastapi import HTTPException

from app.config import settings
from app.db.connection import ConnectionManager

manager = ConnectionManager(settings.database_url)


def get_manager() -> ConnectionManager:
    return manager


async def db_conn() -> AsyncIterator[asyncpg.Connection]:
    try:
        pool = await manager.get_pool()
    except (OSError, asyncpg.PostgresError) as exc:
        raise HTTPException(
            status_code=503,
            detail=(
                "Cannot reach the target PostgreSQL database. Check the "
                f"connection on the Connection page. ({type(exc).__name__})"
            ),
        ) from exc
    async with pool.acquire() as conn:
        yield conn

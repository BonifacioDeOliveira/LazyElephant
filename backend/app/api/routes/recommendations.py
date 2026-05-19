"""The recommendation endpoint — the heart of LazyElephant.

Returns Postgres-native-first advice derived from the rule engine.
"""

from __future__ import annotations

import asyncpg
from fastapi import APIRouter, Depends

from app.api.deps import db_conn
from app.recommendations import rules

router = APIRouter(prefix="/api", tags=["recommendations"])


@router.get("/recommendations")
async def recommendations(
    conn: asyncpg.Connection = Depends(db_conn),
) -> dict:
    return await rules.run_all(conn)

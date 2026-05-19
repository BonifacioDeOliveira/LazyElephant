"""Liveness for the backend itself and for the database under inspection."""

from __future__ import annotations

import asyncpg
from fastapi import APIRouter, Depends

from app.api.deps import db_conn, get_manager
from app.db.connection import ConnectionManager
from app.inspectors import schema_inspector, statements_inspector

router = APIRouter(prefix="/api/health", tags=["health"])


@router.get("")
async def backend_health() -> dict:
    return {"status": "ok", "service": "lazyelephant-backend"}


@router.get("/db")
async def database_health(
    manager: ConnectionManager = Depends(get_manager),
) -> dict:
    """A quick, friendly health snapshot of the target database."""
    try:
        pool = await manager.get_pool()
    except (OSError, asyncpg.PostgresError) as exc:
        return {
            "connected": False,
            "database_url": manager.safe_dsn,
            "error": f"{type(exc).__name__}: {exc}",
        }

    async with pool.acquire() as conn:
        version = await conn.fetchval("SHOW server_version")
        database = await conn.fetchval("SELECT current_database()")
        tables = await schema_inspector.list_tables(conn)
        stats_available = await statements_inspector.is_available(conn)

    no_pk = sum(1 for t in tables if not t["has_primary_key"])
    return {
        "connected": True,
        "database_url": manager.safe_dsn,
        "server_version": version,
        "database": database,
        "checks": {
            "table_count": len(tables),
            "tables_without_primary_key": no_pk,
            "pg_stat_statements_available": stats_available,
        },
    }

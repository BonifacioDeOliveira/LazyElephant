"""Read-only metadata endpoints: databases, schemas, tables, columns,
foreign keys, indexes and query statistics."""

from __future__ import annotations

import asyncpg
from fastapi import APIRouter, Depends, Query

from app.api.deps import db_conn
from app.inspectors import index_inspector, schema_inspector, statements_inspector

router = APIRouter(prefix="/api", tags=["metadata"])


@router.get("/databases")
async def databases(conn: asyncpg.Connection = Depends(db_conn)) -> list[dict]:
    return await schema_inspector.list_databases(conn)


@router.get("/schemas")
async def schemas(conn: asyncpg.Connection = Depends(db_conn)) -> list[dict]:
    return await schema_inspector.list_schemas(conn)


@router.get("/tables")
async def tables(
    schema: str | None = Query(None, description="Restrict to one schema"),
    conn: asyncpg.Connection = Depends(db_conn),
) -> list[dict]:
    return await schema_inspector.list_tables(conn, schema)


@router.get("/tables/{schema}/{table}/columns")
async def columns(
    schema: str,
    table: str,
    conn: asyncpg.Connection = Depends(db_conn),
) -> list[dict]:
    return await schema_inspector.list_columns(conn, schema, table)


@router.get("/foreign-keys")
async def foreign_keys(
    schema: str | None = Query(None),
    conn: asyncpg.Connection = Depends(db_conn),
) -> list[dict]:
    return await schema_inspector.list_foreign_keys(conn, schema)


@router.get("/indexes")
async def indexes(
    schema: str | None = Query(None),
    conn: asyncpg.Connection = Depends(db_conn),
) -> list[dict]:
    return await index_inspector.list_indexes(conn, schema)


@router.get("/statements")
async def statements(
    order_by: str = Query(
        "total_time", pattern="^(total_time|mean_time|calls)$"
    ),
    limit: int = Query(20, ge=1, le=100),
    conn: asyncpg.Connection = Depends(db_conn),
) -> dict:
    available = await statements_inspector.is_available(conn)
    if not available:
        return {
            "available": False,
            "message": (
                "pg_stat_statements is not installed on this database. It is "
                "the single most useful Postgres extension for understanding "
                "query load. Enable it by adding 'pg_stat_statements' to "
                "shared_preload_libraries, restarting, then running "
                "`CREATE EXTENSION pg_stat_statements;`."
            ),
            "statements": [],
        }
    rows = await statements_inspector.top_statements(conn, order_by, limit)
    return {"available": True, "statements": rows}

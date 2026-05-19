"""Reads query statistics from the pg_stat_statements extension.

pg_stat_statements is optional. Every function here first checks availability
and the API surfaces a clear, friendly message when it is not installed rather
than failing — understanding that it is *available to enable* is itself part
of the educational goal.
"""

from __future__ import annotations

import asyncpg


async def is_available(conn: asyncpg.Connection) -> bool:
    return bool(
        await conn.fetchval(
            "SELECT 1 FROM pg_extension WHERE extname = 'pg_stat_statements'"
        )
    )


async def _column_exists(conn: asyncpg.Connection, column: str) -> bool:
    return bool(
        await conn.fetchval(
            """
            SELECT 1 FROM information_schema.columns
            WHERE table_name = 'pg_stat_statements' AND column_name = $1
            """,
            column,
        )
    )


async def top_statements(
    conn: asyncpg.Connection, order_by: str = "total_time", limit: int = 20
) -> list[dict]:
    """Top statements ordered by total time, mean time or call count.

    Column names changed in PostgreSQL 13 (`total_time` -> `total_exec_time`).
    We detect which naming the server uses so this works on PG 12 through 17.
    """
    new_schema = await _column_exists(conn, "total_exec_time")
    total_col = "total_exec_time" if new_schema else "total_time"
    mean_col = "mean_exec_time" if new_schema else "mean_time"

    order_sql = {
        "total_time": f"{total_col} DESC",
        "mean_time": f"{mean_col} DESC",
        "calls": "calls DESC",
    }.get(order_by, f"{total_col} DESC")

    rows = await conn.fetch(
        f"""
        SELECT queryid::text AS queryid,
               left(query, 500) AS query,
               calls,
               round({total_col}::numeric, 2) AS total_ms,
               round({mean_col}::numeric, 2) AS mean_ms,
               rows
        FROM pg_stat_statements
        ORDER BY {order_sql}
        LIMIT $1
        """,
        limit,
    )
    return [dict(r) for r in rows]

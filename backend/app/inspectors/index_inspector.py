"""Reads index metadata, sizes and usage statistics."""

from __future__ import annotations

import asyncpg


async def list_indexes(
    conn: asyncpg.Connection, schema: str | None = None
) -> list[dict]:
    """All non-system indexes with size, scan count and definition.

    `idx_scan` is the number of index scans since stats were last reset; a
    value of 0 on a long-running database is a strong unused-index signal.
    """
    rows = await conn.fetch(
        """
        SELECT n.nspname AS schema,
               t.relname AS table,
               ic.relname AS name,
               pg_get_indexdef(i.indexrelid) AS definition,
               i.indisunique AS is_unique,
               i.indisprimary AS is_primary,
               am.amname AS method,
               pg_relation_size(i.indexrelid) AS size_bytes,
               pg_size_pretty(pg_relation_size(i.indexrelid)) AS size,
               COALESCE(s.idx_scan, 0) AS idx_scan
        FROM pg_index i
        JOIN pg_class ic ON ic.oid = i.indexrelid
        JOIN pg_class t ON t.oid = i.indrelid
        JOIN pg_namespace n ON n.oid = t.relnamespace
        JOIN pg_am am ON am.oid = ic.relam
        LEFT JOIN pg_stat_user_indexes s ON s.indexrelid = i.indexrelid
        WHERE n.nspname NOT IN ('pg_catalog', 'information_schema', 'pg_toast')
          AND ($1::text IS NULL OR n.nspname = $1)
        ORDER BY pg_relation_size(i.indexrelid) DESC
        """,
        schema,
    )
    return [dict(r) for r in rows]

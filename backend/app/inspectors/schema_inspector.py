"""Reads database / schema / table / column / foreign-key metadata.

All queries hit PostgreSQL system catalogs and information_schema only — no
data rows are read, so inspecting a production database is cheap and safe.
"""

from __future__ import annotations

import asyncpg

# Schemas that belong to PostgreSQL itself; hidden from the user by default.
SYSTEM_SCHEMAS = ("pg_catalog", "information_schema", "pg_toast")


async def list_databases(conn: asyncpg.Connection) -> list[dict]:
    rows = await conn.fetch(
        """
        SELECT d.datname AS name,
               pg_size_pretty(pg_database_size(d.datname)) AS size,
               pg_database_size(d.datname) AS size_bytes,
               d.datname = current_database() AS is_current
        FROM pg_database d
        WHERE d.datistemplate = false
        ORDER BY d.datname
        """
    )
    return [dict(r) for r in rows]


async def list_schemas(conn: asyncpg.Connection) -> list[dict]:
    rows = await conn.fetch(
        """
        SELECT n.nspname AS name,
               count(c.oid) FILTER (WHERE c.relkind = 'r') AS table_count
        FROM pg_namespace n
        LEFT JOIN pg_class c ON c.relnamespace = n.oid
        WHERE n.nspname NOT IN ('pg_catalog', 'information_schema', 'pg_toast')
          AND n.nspname NOT LIKE 'pg_temp_%'
          AND n.nspname NOT LIKE 'pg_toast_temp_%'
        GROUP BY n.nspname
        ORDER BY n.nspname
        """
    )
    return [dict(r) for r in rows]


async def list_tables(conn: asyncpg.Connection, schema: str | None = None) -> list[dict]:
    """Tables with size, estimated row count and scan statistics.

    Scan stats come from pg_stat_user_tables and reset on server restart, so
    they describe activity since the last reset rather than all-time.
    """
    rows = await conn.fetch(
        """
        SELECT n.nspname AS schema,
               c.relname AS name,
               c.reltuples::bigint AS estimated_rows,
               pg_total_relation_size(c.oid) AS total_bytes,
               pg_size_pretty(pg_total_relation_size(c.oid)) AS total_size,
               COALESCE(s.seq_scan, 0) AS seq_scan,
               COALESCE(s.idx_scan, 0) AS idx_scan,
               COALESCE(s.n_live_tup, 0) AS n_live_tup,
               COALESCE(s.n_dead_tup, 0) AS n_dead_tup,
               EXISTS (
                   SELECT 1 FROM pg_constraint pc
                   WHERE pc.conrelid = c.oid AND pc.contype = 'p'
               ) AS has_primary_key
        FROM pg_class c
        JOIN pg_namespace n ON n.oid = c.relnamespace
        LEFT JOIN pg_stat_user_tables s
               ON s.relid = c.oid
        WHERE c.relkind = 'r'
          AND n.nspname NOT IN ('pg_catalog', 'information_schema', 'pg_toast')
          AND n.nspname NOT LIKE 'pg_temp_%'
          AND ($1::text IS NULL OR n.nspname = $1)
        ORDER BY pg_total_relation_size(c.oid) DESC
        """,
        schema,
    )
    return [dict(r) for r in rows]


async def list_columns(
    conn: asyncpg.Connection, schema: str, table: str
) -> list[dict]:
    rows = await conn.fetch(
        """
        SELECT column_name AS name,
               data_type,
               is_nullable = 'YES' AS nullable,
               column_default AS default_value,
               ordinal_position
        FROM information_schema.columns
        WHERE table_schema = $1 AND table_name = $2
        ORDER BY ordinal_position
        """,
        schema,
        table,
    )
    return [dict(r) for r in rows]


async def list_foreign_keys(
    conn: asyncpg.Connection, schema: str | None = None
) -> list[dict]:
    rows = await conn.fetch(
        """
        SELECT con.conname AS name,
               ns.nspname AS schema,
               cl.relname AS table,
               att.attname AS column,
               fns.nspname AS references_schema,
               fcl.relname AS references_table,
               fatt.attname AS references_column
        FROM pg_constraint con
        JOIN pg_class cl ON cl.oid = con.conrelid
        JOIN pg_namespace ns ON ns.oid = cl.relnamespace
        JOIN pg_class fcl ON fcl.oid = con.confrelid
        JOIN pg_namespace fns ON fns.oid = fcl.relnamespace
        JOIN pg_attribute att
             ON att.attrelid = con.conrelid AND att.attnum = con.conkey[1]
        JOIN pg_attribute fatt
             ON fatt.attrelid = con.confrelid AND fatt.attnum = con.confkey[1]
        WHERE con.contype = 'f'
          AND ns.nspname NOT IN ('pg_catalog', 'information_schema')
          AND ($1::text IS NULL OR ns.nspname = $1)
        ORDER BY ns.nspname, cl.relname, con.conname
        """,
        schema,
    )
    return [dict(r) for r in rows]


async def list_jsonb_columns(conn: asyncpg.Connection) -> list[dict]:
    """JSONB columns and whether any GIN index covers them.

    Used by the recommendation engine to spot JSONB columns that are queried
    without an index opportunity. The index check is a heuristic: it looks for
    a GIN index whose definition mentions the column name.
    """
    rows = await conn.fetch(
        """
        SELECT n.nspname AS schema,
               c.relname AS table,
               a.attname AS column,
               EXISTS (
                   SELECT 1
                   FROM pg_index i
                   JOIN pg_class ic ON ic.oid = i.indexrelid
                   JOIN pg_am am ON am.oid = ic.relam
                   WHERE i.indrelid = c.oid
                     AND am.amname = 'gin'
                     AND pg_get_indexdef(i.indexrelid) LIKE '%' || a.attname || '%'
               ) AS has_gin_index
        FROM pg_attribute a
        JOIN pg_class c ON c.oid = a.attrelid
        JOIN pg_namespace n ON n.oid = c.relnamespace
        JOIN pg_type t ON t.oid = a.atttypid
        WHERE t.typname = 'jsonb'
          AND a.attnum > 0
          AND NOT a.attisdropped
          AND c.relkind = 'r'
          AND n.nspname NOT IN ('pg_catalog', 'information_schema', 'pg_toast')
        ORDER BY n.nspname, c.relname, a.attname
        """
    )
    return [dict(r) for r in rows]

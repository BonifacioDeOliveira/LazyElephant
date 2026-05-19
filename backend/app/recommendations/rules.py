"""The LazyElephant rule engine.

Philosophy: *Let Postgres work first. Add external infrastructure only when
there is a real bottleneck.*

Every recommendation explains, in beginner-friendly terms:
  - what was observed,
  - the PostgreSQL-native thing to try first ("postgres_native"),
  - and only then, when relevant, an honest "consider_later" note about when
    Redis / Elasticsearch / MongoDB / a queue might actually be justified.

Adding a new check = write one async function `(ctx) -> list[dict]` and add
it to `RULES`. Nothing else needs to change.
"""

from __future__ import annotations

from dataclasses import dataclass

import asyncpg

from app.inspectors import schema_inspector, statements_inspector

# --- Tunable thresholds (kept here so new checks are easy to calibrate) -----

LARGE_TABLE_ROWS = 10_000          # "large enough that a seq scan hurts"
SEQ_SCAN_DOMINANCE = 4             # seq_scan at least Nx idx_scan -> suspicious
DEAD_TUPLE_RATIO = 0.20            # dead/live above this -> vacuum attention
SLOW_QUERY_MEAN_MS = 200.0        # mean execution time considered slow
HOT_QUERY_CALLS = 50              # called often enough that caching is tempting


@dataclass
class RuleContext:
    """Pre-fetched inputs shared by every rule (one DB round-trip each)."""

    conn: asyncpg.Connection
    tables: list[dict]
    indexes: list[dict]
    jsonb_columns: list[dict]
    statements: list[dict]
    stats_available: bool


def _rec(
    rule_id: str,
    severity: str,
    category: str,
    title: str,
    detail: str,
    postgres_native: str,
    consider_later: str | None = None,
    objects: list[str] | None = None,
) -> dict:
    return {
        "id": rule_id,
        "severity": severity,          # "info" | "warning"
        "category": category,
        "title": title,
        "detail": detail,
        "postgres_native": postgres_native,
        "consider_later": consider_later,
        "objects": objects or [],
    }


# --- Individual rules -------------------------------------------------------


async def rule_unused_indexes(ctx: RuleContext) -> list[dict]:
    unused = [
        ix
        for ix in ctx.indexes
        if ix["idx_scan"] == 0 and not ix["is_primary"] and not ix["is_unique"]
    ]
    if not unused:
        return []
    names = [f'{ix["schema"]}.{ix["table"]}.{ix["name"]}' for ix in unused]
    return [
        _rec(
            "unused-index",
            "warning",
            "indexes",
            f"{len(unused)} index(es) appear unused",
            "These indexes have not been used since statistics were last "
            "reset. Every index still has to be updated on every INSERT/"
            "UPDATE/DELETE and consumes disk, so unused indexes are pure "
            "cost. Confirm the stats window is long enough before dropping.",
            "Verify with `SELECT * FROM pg_stat_user_indexes` over a "
            "representative period, then `DROP INDEX CONCURRENTLY` the ones "
            "that stay at zero.",
            objects=names,
        )
    ]


async def rule_seq_scans_on_large_tables(ctx: RuleContext) -> list[dict]:
    hits = [
        t
        for t in ctx.tables
        if t["n_live_tup"] >= LARGE_TABLE_ROWS
        and t["seq_scan"] >= SEQ_SCAN_DOMINANCE * max(t["idx_scan"], 1)
    ]
    if not hits:
        return []
    names = [f'{t["schema"]}.{t["name"]}' for t in hits]
    return [
        _rec(
            "seq-scan-large-table",
            "warning",
            "scans",
            f"{len(hits)} large table(s) are mostly sequentially scanned",
            "A sequential scan reads every row in the table. On large tables "
            "that is slow and gets slower as data grows. These tables are "
            "scanned far more often than they use an index, which usually "
            "means a frequently-filtered column has no supporting index.",
            "Run `EXPLAIN (ANALYZE, BUFFERS) <your query>` on a typical query "
            "against the table. If you see `Seq Scan` on a large table with a "
            "selective `WHERE`, add a B-tree index on that column "
            "(`CREATE INDEX CONCURRENTLY ...`) and re-check the plan.",
            objects=names,
        )
    ]


async def rule_tables_without_primary_key(ctx: RuleContext) -> list[dict]:
    no_pk = [t for t in ctx.tables if not t["has_primary_key"]]
    if not no_pk:
        return []
    names = [f'{t["schema"]}.{t["name"]}' for t in no_pk]
    return [
        _rec(
            "no-primary-key",
            "info",
            "schema",
            f"{len(no_pk)} table(s) have no primary key",
            "Tables without a primary key make row identity ambiguous, block "
            "many replication/CDC tools, and often hint at missing indexes "
            "for lookups and joins.",
            "Add a primary key — a natural key if one exists, otherwise "
            "`ADD COLUMN id bigint GENERATED ALWAYS AS IDENTITY PRIMARY KEY`.",
            objects=names,
        )
    ]


async def rule_dead_tuples(ctx: RuleContext) -> list[dict]:
    bloated = [
        t
        for t in ctx.tables
        if t["n_live_tup"] > 0
        and t["n_dead_tup"] / t["n_live_tup"] >= DEAD_TUPLE_RATIO
    ]
    if not bloated:
        return []
    names = [f'{t["schema"]}.{t["name"]}' for t in bloated]
    return [
        _rec(
            "dead-tuples",
            "warning",
            "maintenance",
            f"{len(bloated)} table(s) have a high dead-tuple ratio",
            "Dead tuples are old row versions left behind by UPDATE/DELETE. "
            "They bloat the table and slow scans until VACUUM reclaims them. "
            "This is a Postgres tuning issue, not a reason for new "
            "infrastructure.",
            "Run `VACUUM (ANALYZE) <table>` now, and if it recurs tune "
            "autovacuum for the table (e.g. lower "
            "`autovacuum_vacuum_scale_factor`).",
            objects=names,
        )
    ]


async def rule_jsonb_without_gin(ctx: RuleContext) -> list[dict]:
    unindexed = [c for c in ctx.jsonb_columns if not c["has_gin_index"]]
    if not unindexed:
        return []
    names = [f'{c["schema"]}.{c["table"]}.{c["column"]}' for c in unindexed]
    return [
        _rec(
            "jsonb-no-gin",
            "info",
            "jsonb",
            f"{len(unindexed)} JSONB column(s) without a GIN index",
            "You are already storing flexible/semi-structured data in JSONB "
            "— that is Postgres doing a document database's job. Without an "
            "index, containment/key queries on JSONB do a sequential scan.",
            "If you query these columns with `@>`, `?`, or key lookups, add "
            "`CREATE INDEX ... USING gin (col jsonb_path_ops)` (or a plain "
            "`gin (col)` for key-existence queries).",
            consider_later="A separate document store like MongoDB is only "
            "worth it if you outgrow what JSONB + GIN can do — measure first.",
            objects=names,
        )
    ]


async def rule_text_search(ctx: RuleContext) -> list[dict]:
    if not ctx.stats_available:
        return []
    candidates = []
    for s in ctx.statements:
        q = (s["query"] or "").lower()
        if "to_tsvector" in q or "@@" in q:
            continue  # already using full-text search
        if "ilike '%" in q or "like '%" in q or " ilike " in q:
            candidates.append(s)
    if not candidates:
        return []
    samples = [c["query"][:120] for c in candidates[:3]]
    return [
        _rec(
            "text-search",
            "info",
            "search",
            "Leading-wildcard text search detected",
            "Queries using `ILIKE '%term%'` cannot use a normal B-tree index "
            "and fall back to scanning. This is the classic moment people "
            "reach for Elasticsearch — usually too early.",
            "For fuzzy / substring matching enable `pg_trgm` and add a GIN "
            "trigram index: `CREATE EXTENSION pg_trgm; CREATE INDEX ... USING "
            "gin (col gin_trgm_ops)`. For natural-language search use "
            "built-in full-text search (`to_tsvector`/`tsquery` + a GIN "
            "index).",
            consider_later="Elasticsearch/OpenSearch starts to pay off only "
            "with very large corpora, relevance tuning, faceting or "
            "aggregations that outgrow Postgres FTS — not for a few LIKEs.",
            objects=samples,
        )
    ]


async def rule_slow_queries(ctx: RuleContext) -> list[dict]:
    if not ctx.stats_available:
        return []
    slow = [
        s for s in ctx.statements if float(s["mean_ms"]) >= SLOW_QUERY_MEAN_MS
    ]
    if not slow:
        return []
    samples = [
        f'{s["mean_ms"]} ms avg ({s["calls"]} calls): {s["query"][:90]}'
        for s in slow[:3]
    ]
    return [
        _rec(
            "slow-query",
            "warning",
            "performance",
            f"{len(slow)} statement(s) are slow on average",
            "These statements have a high mean execution time. Before "
            "caching results elsewhere, find out *why* they are slow — it is "
            "usually a missing index or an avoidable scan.",
            "For each one run `EXPLAIN (ANALYZE, BUFFERS)`. Read it bottom-up: "
            "the indented nodes run first. Look for `Seq Scan` on big tables, "
            "a large gap between estimated and actual rows (stale stats — "
            "`ANALYZE`), or sorts spilling to disk. Add the index the plan "
            "implies and re-measure.",
            objects=samples,
        )
    ]


async def rule_caching_before_redis(ctx: RuleContext) -> list[dict]:
    if not ctx.stats_available:
        return []
    hot_aggregates = [
        s
        for s in ctx.statements
        if s["calls"] >= HOT_QUERY_CALLS
        and "group by" in (s["query"] or "").lower()
    ]
    if not hot_aggregates:
        return []
    samples = [
        f'{s["calls"]} calls, {s["mean_ms"]} ms avg: {s["query"][:90]}'
        for s in hot_aggregates[:3]
    ]
    return [
        _rec(
            "caching-opportunity",
            "info",
            "caching",
            "Frequently-repeated aggregate queries detected",
            "The same aggregate/`GROUP BY` queries run very often. This is "
            "where teams add Redis to cache results — but Postgres can often "
            "absorb this itself.",
            "First make the query fast (index the grouped/filtered columns). "
            "If the result only needs to be near-real-time, use a "
            "`MATERIALIZED VIEW` refreshed on a schedule "
            "(`REFRESH MATERIALIZED VIEW CONCURRENTLY`), or a summary table "
            "updated by trigger.",
            consider_later="Reach for Redis when you genuinely need "
            "sub-millisecond reads at high concurrency, cross-service shared "
            "cache, or TTL/eviction semantics Postgres should not emulate — "
            "after the query itself is already tuned.",
            objects=samples,
        )
    ]


# Registry — append new rule functions here; the engine does the rest.
RULES = [
    rule_unused_indexes,
    rule_seq_scans_on_large_tables,
    rule_tables_without_primary_key,
    rule_dead_tuples,
    rule_jsonb_without_gin,
    rule_text_search,
    rule_slow_queries,
    rule_caching_before_redis,
]


async def build_context(conn: asyncpg.Connection) -> RuleContext:
    from app.inspectors import index_inspector

    stats_available = await statements_inspector.is_available(conn)
    statements = (
        await statements_inspector.top_statements(conn, "total_time", 50)
        if stats_available
        else []
    )
    return RuleContext(
        conn=conn,
        tables=await schema_inspector.list_tables(conn),
        indexes=await index_inspector.list_indexes(conn),
        jsonb_columns=await schema_inspector.list_jsonb_columns(conn),
        statements=statements,
        stats_available=stats_available,
    )


async def run_all(conn: asyncpg.Connection) -> dict:
    ctx = await build_context(conn)
    recommendations: list[dict] = []
    for rule in RULES:
        recommendations.extend(await rule(ctx))

    order = {"warning": 0, "info": 1}
    recommendations.sort(key=lambda r: order.get(r["severity"], 2))
    return {
        "philosophy": "Let Postgres work first. Add external infrastructure "
        "only when there is a real bottleneck.",
        "pg_stat_statements_available": ctx.stats_available,
        "count": len(recommendations),
        "recommendations": recommendations,
    }

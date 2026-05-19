"""Connection management for the PostgreSQL database under inspection.

LazyElephant inspects an external PostgreSQL database. The target connection
is configurable at runtime (from the Connection page) without restarting the
backend. A single asyncpg pool is kept for the active DSN and recreated when
the DSN changes.
"""

from __future__ import annotations

import asyncpg

# asyncpg does not accept the "+driver" suffix some ORMs use; normalise it.
_SCHEME_FIXES = {
    "postgresql+asyncpg://": "postgresql://",
    "postgres+asyncpg://": "postgresql://",
}


def normalize_dsn(dsn: str) -> str:
    dsn = dsn.strip()
    for bad, good in _SCHEME_FIXES.items():
        if dsn.startswith(bad):
            return good + dsn[len(bad):]
    return dsn


class ConnectionManager:
    """Holds the active DSN and a lazily-created asyncpg pool."""

    def __init__(self, dsn: str) -> None:
        self._dsn = normalize_dsn(dsn)
        self._pool: asyncpg.Pool | None = None

    @property
    def dsn(self) -> str:
        return self._dsn

    @property
    def safe_dsn(self) -> str:
        """DSN with the password redacted, safe to return over the API."""
        dsn = self._dsn
        if "@" not in dsn or "://" not in dsn:
            return dsn
        scheme, rest = dsn.split("://", 1)
        creds, _, host = rest.partition("@")
        if ":" in creds:
            user = creds.split(":", 1)[0]
            creds = f"{user}:****"
        return f"{scheme}://{creds}@{host}"

    async def get_pool(self) -> asyncpg.Pool:
        if self._pool is None:
            self._pool = await asyncpg.create_pool(
                self._dsn, min_size=1, max_size=5, command_timeout=30
            )
        return self._pool

    async def reconfigure(self, dsn: str) -> None:
        """Switch to a new DSN, validating it before discarding the old pool."""
        new_dsn = normalize_dsn(dsn)
        # Validate the new DSN with a throwaway connection before committing.
        conn = await asyncpg.connect(new_dsn, timeout=10)
        await conn.close()

        old_pool = self._pool
        self._dsn = new_dsn
        self._pool = None
        if old_pool is not None:
            await old_pool.close()

    async def test(self) -> dict:
        """Return basic liveness info for the active connection."""
        pool = await self.get_pool()
        async with pool.acquire() as conn:
            version: str = await conn.fetchval("SHOW server_version")
            database: str = await conn.fetchval("SELECT current_database()")
        return {"ok": True, "server_version": version, "database": database}

    async def close(self) -> None:
        if self._pool is not None:
            await self._pool.close()
            self._pool = None

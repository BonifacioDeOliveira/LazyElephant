"""Configure and test the PostgreSQL connection at runtime.

No persistence and no auth (local developer tool): the DSN lives in process
memory and resets when the backend restarts, falling back to the env default.
"""

from __future__ import annotations

import asyncpg
from fastapi import APIRouter, Depends

from app.api.deps import get_manager
from app.db.connection import ConnectionManager
from app.models.schemas import ConnectionRequest, ConnectionStatus

router = APIRouter(prefix="/api/connection", tags=["connection"])


async def _status(manager: ConnectionManager) -> ConnectionStatus:
    try:
        info = await manager.test()
        return ConnectionStatus(
            connected=True,
            database_url=manager.safe_dsn,
            server_version=info["server_version"],
            database=info["database"],
        )
    except (OSError, asyncpg.PostgresError) as exc:
        return ConnectionStatus(
            connected=False,
            database_url=manager.safe_dsn,
            error=f"{type(exc).__name__}: {exc}",
        )


@router.get("", response_model=ConnectionStatus)
async def get_connection(
    manager: ConnectionManager = Depends(get_manager),
) -> ConnectionStatus:
    return await _status(manager)


@router.post("", response_model=ConnectionStatus)
async def set_connection(
    body: ConnectionRequest,
    manager: ConnectionManager = Depends(get_manager),
) -> ConnectionStatus:
    try:
        await manager.reconfigure(body.database_url)
    except (OSError, asyncpg.PostgresError) as exc:
        return ConnectionStatus(
            connected=False,
            database_url=manager.safe_dsn,
            error=(
                f"Could not connect with the supplied DSN "
                f"({type(exc).__name__}: {exc}). The previous connection is "
                f"kept."
            ),
        )
    return await _status(manager)


@router.post("/test", response_model=ConnectionStatus)
async def test_connection(
    manager: ConnectionManager = Depends(get_manager),
) -> ConnectionStatus:
    return await _status(manager)

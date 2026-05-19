"""LazyElephant backend entrypoint.

A PostgreSQL-first inspection tool: it reads catalog metadata and (when
available) pg_stat_statements, then recommends PostgreSQL-native solutions
before any external infrastructure.
"""

from __future__ import annotations

from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.api.deps import manager
from app.api.routes import connection, databases, health, recommendations


@asynccontextmanager
async def lifespan(app: FastAPI):
    yield
    await manager.close()


app = FastAPI(
    title="LazyElephant",
    version="0.1.0",
    summary="Let Postgres work first.",
    lifespan=lifespan,
)

# Local developer tool: the Vite dev server runs on 5173. Allow it broadly so
# setup is friction-free. (No auth/credentials are involved.)
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(health.router)
app.include_router(connection.router)
app.include_router(databases.router)
app.include_router(recommendations.router)


@app.get("/")
async def root() -> dict:
    return {
        "name": "LazyElephant",
        "philosophy": "Let Postgres work first. Add external infrastructure "
        "only when there is a real bottleneck.",
        "docs": "/docs",
    }

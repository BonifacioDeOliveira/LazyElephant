"""Application configuration loaded from environment variables.

LazyElephant runs as a local desktop tool: the FastAPI backend is started as
a sidecar process by the Tauri shell and only ever listens on loopback.
"""

from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_prefix="LAZYELEPHANT_", env_file=".env")

    # Where the sidecar HTTP server listens. Kept on loopback on purpose —
    # this is a single-user local tool, not a network service.
    host: str = "127.0.0.1"
    port: int = 8765

    # Connection inspected on startup. The user normally points this at their
    # own local PostgreSQL from the Connection page; this is just a sensible
    # first guess for a typical local install.
    database_url: str = "postgresql://postgres@localhost:5432/postgres"


settings = Settings()

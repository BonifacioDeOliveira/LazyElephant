"""Request/response models. Read endpoints return plain catalog rows; only
inputs that need validation are modelled here."""

from pydantic import BaseModel, Field


class ConnectionRequest(BaseModel):
    database_url: str = Field(
        ...,
        min_length=1,
        description="PostgreSQL DSN, e.g. postgresql://user:pass@host:5432/db",
        examples=["postgresql://lazy:lazy@localhost:5432/lazyelephant_demo"],
    )


class ConnectionStatus(BaseModel):
    connected: bool
    database_url: str  # password-redacted
    server_version: str | None = None
    database: str | None = None
    error: str | None = None

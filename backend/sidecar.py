"""Sidecar entrypoint.

This is what PyInstaller freezes into a single binary and what the Tauri
shell spawns on launch. It only ever binds to loopback. Port/host can be
overridden via CLI args (Tauri passes them) or LAZYELEPHANT_* env vars.

    lazyelephant-backend --port 8765 --host 127.0.0.1
"""

from __future__ import annotations

import argparse

import uvicorn

from app.config import settings
from app.main import app


def main() -> None:
    parser = argparse.ArgumentParser(prog="lazyelephant-backend")
    parser.add_argument("--host", default=settings.host)
    parser.add_argument("--port", type=int, default=settings.port)
    args = parser.parse_args()

    uvicorn.run(app, host=args.host, port=args.port, log_level="info")


if __name__ == "__main__":
    main()

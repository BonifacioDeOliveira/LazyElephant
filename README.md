# 🐘 LazyElephant

**Let Postgres work first. Add external infrastructure only when there is a real bottleneck.**

LazyElephant is a local desktop app that connects to *your* PostgreSQL and
helps you understand, inspect and optimize it — before you reach for Redis,
Elasticsearch, MongoDB, a queue, or a heavy observability stack.

It is **not** another pgAdmin clone. It is a friendly assistant that points
out what Postgres can already solve natively: missing/unused indexes,
sequential scans, JSONB indexing, full-text search / `pg_trgm`, materialized
views, and more — always recommending the PostgreSQL-native fix first, and
only mentioning external tools as an honest *"consider later, if…"*.

---

## What it looks like

A native window (no browser, no terminal once installed) with six pages:

| Page | What it shows |
|------|----------------|
| **Dashboard** | Connection + database overview at a glance |
| **Tables** | Sizes, row estimates, sequential vs index scan activity |
| **Indexes** | Every index, its size, and whether it is actually used |
| **Queries** | Top queries from `pg_stat_statements` (calls / total / mean) |
| **Recommendations** | Postgres-native advice, with "consider later" notes |
| **Connection** | Point it at your own local PostgreSQL |

## Architecture

```
┌─────────────── LazyElephant (native window) ───────────────┐
│  Tauri (Rust)                                               │
│   ├── React + TypeScript UI (Vite)                          │
│   └── spawns/kills ──► FastAPI sidecar (Python, PyInstaller) │
│                              │  loopback only :8765          │
└──────────────────────────────┼─────────────────────────────┘
                                ▼
                     your local PostgreSQL
```

- The Python backend (`backend/`) does all inspection via read-only catalog
  and `pg_stat_statements` queries. Inspection, the rule engine, and the API
  routes are kept in separate modules so new checks are easy to add.
- Tauri owns the window and the backend process lifecycle, so you never
  manage a server by hand.
- Nothing is sent anywhere. The backend listens only on `127.0.0.1`.

## Requirements (to build from source)

- **Rust** ≥ 1.77 and the [Tauri prerequisites](https://tauri.app/start/prerequisites/) for your OS
- **Node.js** ≥ 18
- **Python** 3.11–3.13 recommended for freezing the sidecar
  (PyInstaller wheel coverage is best there; override with `PYTHON=python3.12`)

## Build & run

```bash
# 1. Development (hot-reloading UI + native window)
./scripts/dev.sh                # freezes the sidecar once, then `tauri dev`
./scripts/dev.sh --rebuild      # refreeze the Python backend

# 2. Distributable app bundle
./scripts/build.sh              # output in frontend/src-tauri/target/release/bundle/
```

App icons are required only for `build.sh` (bundling). Generate them once
from any square PNG:

```bash
cd frontend && npm install && npm run tauri icon path/to/elephant.png
```

## Connecting to your database

Open the app → **Connection** page → paste your URL, e.g.:

```
postgresql://user:password@localhost:5432/your_db
```

The connection lives only in memory while the app is open; nothing is written
to disk and there is no authentication layer (it is a single-user local tool).

For the richest recommendations, enable `pg_stat_statements` on your database
(the app will tell you how if it is off).

## No database to try it on? (optional demo)

A throwaway PostgreSQL with intentionally imperfect sample data:

```bash
docker compose up -d demo-db
# connect with: postgresql://lazy:lazy@localhost:5432/lazyelephant_demo
```

## Project layout

```
backend/                 FastAPI sidecar (Python)
  app/db/                connection manager (asyncpg, runtime DSN)
  app/inspectors/        schema / index / statements inspectors
  app/recommendations/   the rule engine (add checks here)
  app/api/routes/        connection · health · databases · recommendations
  sidecar.py             PyInstaller entrypoint
frontend/                React + TypeScript (Vite)
  src/pages/             the six pages
  src-tauri/             Tauri desktop shell (spawns the sidecar)
db/init/                 demo seed
scripts/                 dev.sh · build.sh
```

## Status

MVP / first iteration. No auth, no AI/LLM features, no paid services — by
design. Contributions and new recommendation rules are welcome.

## License

MIT

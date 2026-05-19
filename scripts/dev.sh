#!/usr/bin/env bash
# Run LazyElephant in development (hot-reloading webview + native window).
# The Python sidecar is frozen once; pass --rebuild to refreeze it.
set -euo pipefail

ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
TRIPLE="$(rustc -Vv | sed -n 's/host: //p')"
SIDECAR="$ROOT/frontend/src-tauri/binaries/lazyelephant-backend-$TRIPLE"

if [[ "${1:-}" == "--rebuild" || ! -x "$SIDECAR" ]]; then
  bash "$ROOT/scripts/_build_sidecar.sh"
fi

cd "$ROOT/frontend"
[[ -d node_modules ]] || npm install
npm run tauri dev

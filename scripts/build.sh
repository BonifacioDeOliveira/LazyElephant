#!/usr/bin/env bash
# Produce a distributable LazyElephant desktop app (native installer/bundle).
set -euo pipefail

ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"

bash "$ROOT/scripts/_build_sidecar.sh"

ICONS="$ROOT/frontend/src-tauri/icons"
if [[ ! -f "$ICONS/icon.icns" && ! -f "$ICONS/128x128.png" ]]; then
  cat <<'MSG'
==> App icons are missing.
    `tauri dev` works without them, but `tauri build` (bundling) needs them.
    Generate from any square PNG (>=1024px):

      cd frontend && npm install && npm run tauri icon path/to/elephant.png

    Then re-run scripts/build.sh.
MSG
  exit 1
fi

cd "$ROOT/frontend"
[[ -d node_modules ]] || npm install
npm run tauri build
echo "==> Done. Bundle is in frontend/src-tauri/target/release/bundle/"

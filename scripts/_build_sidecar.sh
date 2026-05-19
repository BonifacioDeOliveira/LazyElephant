#!/usr/bin/env bash
# Builds the Python FastAPI backend into a single binary and places it where
# Tauri expects the sidecar (binaries/lazyelephant-backend-<target-triple>).
#
# Override the interpreter with PYTHON=python3.12 if your default python3 is
# too new for the dependency wheels (PyInstaller works best on 3.11–3.13).
set -euo pipefail

ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
PYTHON="${PYTHON:-python3}"
VENV="$ROOT/.venv-sidecar"

echo "==> Preparing build venv ($PYTHON)"
"$PYTHON" -m venv "$VENV"
# shellcheck disable=SC1091
source "$VENV/bin/activate"
pip install --quiet --upgrade pip
pip install --quiet -r "$ROOT/backend/requirements.txt" pyinstaller

echo "==> Freezing backend with PyInstaller"
cd "$ROOT/backend"
pyinstaller lazyelephant-backend.spec --noconfirm --clean \
  --distpath "$ROOT/backend/dist" --workpath "$ROOT/backend/build"

TRIPLE="$(rustc -Vv | sed -n 's/host: //p')"
DEST="$ROOT/frontend/src-tauri/binaries"
mkdir -p "$DEST"
cp "$ROOT/backend/dist/lazyelephant-backend" \
   "$DEST/lazyelephant-backend-$TRIPLE"
chmod +x "$DEST/lazyelephant-backend-$TRIPLE"

deactivate
echo "==> Sidecar ready: binaries/lazyelephant-backend-$TRIPLE"

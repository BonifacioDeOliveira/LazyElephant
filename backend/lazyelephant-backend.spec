# PyInstaller spec for the LazyElephant FastAPI sidecar.
# Built into a single binary that the Tauri shell spawns on launch.
#
#   pyinstaller lazyelephant-backend.spec --noconfirm
#
# Output: dist/lazyelephant-backend  (renamed per Tauri's target-triple
# convention by scripts/build.sh).

from PyInstaller.utils.hooks import collect_all, collect_submodules

hiddenimports = collect_submodules("uvicorn")
datas, binaries = [], []
for pkg in ("asyncpg", "fastapi", "pydantic", "pydantic_core", "pydantic_settings"):
    d, b, h = collect_all(pkg)
    datas += d
    binaries += b
    hiddenimports += h

a = Analysis(
    ["sidecar.py"],
    pathex=["."],
    binaries=binaries,
    datas=datas,
    hiddenimports=hiddenimports,
    noarchive=False,
)
pyz = PYZ(a.pure)

exe = EXE(
    pyz,
    a.scripts,
    a.binaries,
    a.datas,
    [],
    name="lazyelephant-backend",
    console=True,        # no window; stdout/stderr captured by Tauri
    strip=False,
    upx=False,
)
# Passing a.binaries/a.datas into EXE (and no COLLECT below) yields a
# single-file executable.

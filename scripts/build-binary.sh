#!/usr/bin/env bash
set -euo pipefail

cd -- "$(dirname -- "${BASH_SOURCE[0]}")/.."
mkdir -p build

exec "${BUILD_PYTHON:-python3}" -m PyInstaller \
  --name cam-ingestion --onefile --noconfirm \
  --paths . --specpath build --workpath build/pyinstaller --distpath dist \
  --collect-submodules uvicorn \
  deploy/binary_entry.py

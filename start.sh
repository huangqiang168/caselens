#!/usr/bin/env sh
# CaseLens 一键启动（macOS / Linux）
cd "$(dirname "$0")" || exit 1
if command -v python3 >/dev/null 2>&1; then
  exec python3 app.py
elif command -v python >/dev/null 2>&1; then
  exec python app.py
else
  echo "[CaseLens] Python 3.10+ not found. Install it from https://www.python.org/downloads/"
  exit 1
fi

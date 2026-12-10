#!/usr/bin/env bash
# JARVIS masaustu uygulamasini baslatir (Linux/macOS)
set -e
cd "$(dirname "$0")"
if [ -x ".venv/bin/python" ]; then
  PY=".venv/bin/python"
else
  PY="python3"
fi
exec "$PY" -m jarvis app "$@"

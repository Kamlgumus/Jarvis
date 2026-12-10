#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")/.."
python3 -m venv .venv
.venv/bin/pip install --upgrade pip
.venv/bin/pip install -r requirements-desktop.txt
echo "Kurulum tamam. Baslatmak icin: ./start.sh"

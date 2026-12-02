#!/bin/bash
# Installe les dependances des 3 spikes back-end (Linux / Ubuntu).
# Usage, depuis spikes/backend : ./install-deps.sh
set -e
cd "$(dirname "$0")"

command -v go >/dev/null || sudo apt install -y golang-go
dpkg -s python3-venv >/dev/null 2>&1 || sudo apt install -y python3-venv

echo "=== FastAPI ==="
python3 -m venv fastapi/.venv
fastapi/.venv/bin/pip install -q -r fastapi/requirements.txt

echo "=== NestJS ==="
(cd nestjs && npm ci --no-audit --no-fund)

echo "=== Go ==="
(cd go && go mod download)

echo "OK"

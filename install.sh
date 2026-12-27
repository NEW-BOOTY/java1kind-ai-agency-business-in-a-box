#!/usr/bin/env bash
# Copyright © Devin B. Royal. All Rights Reserved.
# AI Agency Business-in-a-Box — Installation Script
# Product ID: J1K-AAB-001
set -euo pipefail
PRODUCT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
DATA_DIR="${HOME}/.java1kind/aab"
mkdir -p "$DATA_DIR/logs" "$DATA_DIR/backups" "$DATA_DIR/data"
cd "$PRODUCT_DIR"
python3 -m venv "$DATA_DIR/venv" 2>/dev/null || true
"$DATA_DIR/venv/bin/pip" install -q --upgrade pip
"$DATA_DIR/venv/bin/pip" install -q -r requirements.txt
echo "AI Agency Business-in-a-Box installed successfully."
echo "Run ./start.sh to launch."
# Copyright © Devin B. Royal. All Rights Reserved.

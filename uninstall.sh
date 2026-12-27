#!/usr/bin/env bash
# Copyright © Devin B. Royal. All Rights Reserved.
DATA_DIR="${HOME}/.java1kind/aab"
read -r -p "Remove all AI Agency Business-in-a-Box data and virtual environment? [y/N] " confirm
if [[ "$confirm" =~ ^[Yy]$ ]]; then
  ./stop.sh 2>/dev/null || true
  rm -rf "$DATA_DIR"
  echo "AI Agency Business-in-a-Box uninstalled."
fi
# Copyright © Devin B. Royal. All Rights Reserved.

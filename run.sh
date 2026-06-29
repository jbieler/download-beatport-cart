#!/bin/bash
set -e
SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
export PLAYWRIGHT_BROWSERS_PATH="$SCRIPT_DIR/.browsers"
"$SCRIPT_DIR/venv/bin/python" "$SCRIPT_DIR/main.py"

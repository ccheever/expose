#!/usr/bin/env bash
# @ref LLP 0096#python-font-toolchain — keep the font toolchain isolated in a dedicated repo-local venv

set -euo pipefail

ROOT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")/../.." && pwd)"
VENV_DIR="$ROOT_DIR/.venv/fonts"
PYTHON_BIN="${PYTHON_BIN:-python3}"

echo "==> Creating font toolchain venv at $VENV_DIR"
"$PYTHON_BIN" -m venv "$VENV_DIR"

echo "==> Upgrading pip"
"$VENV_DIR/bin/python" -m pip install --upgrade pip

echo "==> Installing font dependencies"
"$VENV_DIR/bin/pip" install -r "$ROOT_DIR/scripts/fonts/requirements.txt"

echo
echo "Font toolchain is ready."
echo "Activate it with:"
echo "  source \"$VENV_DIR/bin/activate\""

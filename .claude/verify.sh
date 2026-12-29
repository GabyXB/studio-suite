#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")/.."
# a session started before uv was installed does not have it on the PATH yet
if ! command -v uv >/dev/null && [ -n "${LOCALAPPDATA:-}" ]; then
  for exe in "$(cygpath -u "$LOCALAPPDATA")"/Microsoft/WinGet/Packages/astral-sh.uv_*/uv.exe; do
    PATH="$PATH:$(dirname "$exe")"
  done
fi
uv run ruff check .
uv run mypy src
uv run pytest -q --tb=line

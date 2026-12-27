#!/bin/bash
# mesa <comando>: o "python -m mesa" de qualquer pasta (docs/MESA_PAGINA.md). O equivalente Mac do mesa.cmd.
RAIZ="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd -P)"
cd "$RAIZ/worldgen" || exit 1
PY="$RAIZ/worldgen/.venv/bin/python"
[ -x "$PY" ] || PY=python3
exec "$PY" -m mesa "$@"

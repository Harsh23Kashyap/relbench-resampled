#!/bin/bash
# Clean rerun: fresh venv from uv.lock, uv cache off, empty bytecode prefix, new run directory.
set -euo pipefail
PKG=.
VENV="$PKG/.venv-rerun-1"
PYC="$PKG/.pyc-rerun-1"
LOG="$PKG/results/logs/rerun-1-build.log"
if [ -e "$VENV" ] || [ -e "$PYC" ]; then
  echo "fresh paths already exist; refusing to reuse them" >&2
  exit 2
fi
mkdir -p "$PYC"
export UV_NO_CACHE=1 UV_PROJECT_ENVIRONMENT="$VENV" PYTHONDONTWRITEBYTECODE=1 PYTHONPYCACHEPREFIX="$PYC"
date '+build start %Y-%m-%dT%H:%M:%S%z' > "$LOG"
uv sync --frozen --no-cache --project "$PKG/environment" --python 3.12 >> "$LOG" 2>&1
"$VENV/bin/python" -c "import relbench, numpy, sklearn; print('relbench', relbench.__file__); print('numpy', numpy.__version__); print('sklearn', sklearn.__version__)" >> "$LOG" 2>&1
date '+build end %Y-%m-%dT%H:%M:%S%z' >> "$LOG"
S302_PYTHON="$VENV/bin/python" python3 "$PKG/scripts/launch_amendment.py" a1-rerun-1

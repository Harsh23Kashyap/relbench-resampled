#!/bin/bash
# AMENDMENT-2 clean rerun, step 1: a fresh venv from environment/gnn/uv.lock outside environment/, uv cache off.
set -euo pipefail
PKG=.
VENV="$PKG/.venv-a2-rerun-1"
LOG="$PKG/results/logs/a2-rerun-1-build.log"
if [ -e "$VENV" ] || [ -e "$LOG" ]; then
  echo "fresh paths already exist; refusing to reuse them" >&2
  exit 2
fi
export UV_NO_CACHE=1 UV_PROJECT_ENVIRONMENT="$VENV" PYTHONDONTWRITEBYTECODE=1
date '+build start %Y-%m-%dT%H:%M:%S%z' > "$LOG"
uv sync --frozen --no-cache --project "$PKG/environment/gnn" --python 3.12 >> "$LOG" 2>&1
"$VENV/bin/python" -c "import relbench, torch, torch_geometric, torch_frame, sklearn; print('relbench', relbench.__file__); print('torch', torch.__version__); print('pyg', torch_geometric.__version__); print('sklearn', sklearn.__version__)" >> "$LOG" 2>&1
date '+build end %Y-%m-%dT%H:%M:%S%z' >> "$LOG"
echo "built $VENV"

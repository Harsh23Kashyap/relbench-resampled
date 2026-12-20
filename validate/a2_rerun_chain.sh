#!/bin/bash
# AMENDMENT-2 clean rerun after a2-main frees the model slot: train seeds 0, 1, 42, delete the venv, compare.
set -uo pipefail
PKG=.
VENV="$PKG/.venv-a2-rerun-1"
CMP_PY="$PKG/environment/gnn/.venv/bin/python"
if [ ! -e "$PKG/results/extension-run-a2-main.json" ]; then
  echo "a2-main has not written its run record; the rerun compares against a finished run only" >&2
  exit 3
fi
if ! python3 -c "import json,sys; r=json.load(open('$PKG/results/extension-run-a2-main.json')); sys.exit(0 if r.get('exit_code') == 0 else 1)"; then
  echo "a2-main did not finish with exit code 0; no rerun" >&2
  exit 3
fi
date '+rerun start %Y-%m-%dT%H:%M:%S%z'
python3 "$PKG/validate/a2_clean_rerun.py" "$VENV/bin/python"
rc=$?
echo "rerun exit $rc"
rm -rf "$VENV"
[ -e "$VENV" ] && echo "venv still present" || echo "fresh venv deleted"
date '+compare start %Y-%m-%dT%H:%M:%S%z'
PYTHONDONTWRITEBYTECODE=1 "$CMP_PY" "$PKG/validate/compare_a2_rerun.py"
echo "compare exit $?"
# dry run of the A2 validator into private scratch; the record in results/ is written by the next stage
cd "$PKG" && PYTHONDONTWRITEBYTECODE=1 "$CMP_PY" "$PKG/validate/validate_amendment2.py" a2-main --out "private/scratch/a2-validate-dev/final-dry-$(date +%H%M%S).json"
echo "validator dry run exit $?"

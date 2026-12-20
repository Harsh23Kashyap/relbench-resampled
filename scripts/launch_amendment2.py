"""Launch the amendment-2 runner (AMENDMENT-2.md) and write its run record.

Usage: launch_amendment2.py <run_name> [runner flags]   (a2-main, a2-rerun-1, ...)
The runner keeps one gzip receipt per training call; this launcher records the whole run in
results/extension-run-<run_name>.json and refuses to overwrite it. A cut run can be launched
again: the runner skips every (task, seed) already done, and the record is written once, at the end
of the launch that finishes.
"""
import json
import os
import subprocess
import sys
import time
from datetime import datetime, timezone
from pathlib import Path

PKG = Path(__file__).resolve().parents[1]
PY = os.environ.get("S302_GNN_PYTHON", str(PKG / "environment" / "gnn" / ".venv" / "bin" / "python"))


def now():
    return datetime.now(timezone.utc).astimezone().isoformat(timespec="seconds")


def main():
    if len(sys.argv) < 2:
        print(__doc__, file=sys.stderr)
        return 2
    run, extra = sys.argv[1], sys.argv[2:]
    out = PKG / "results" / f"extension-run-{run}.json"
    if out.exists():
        print(f"{out} exists; refusing to overwrite", file=sys.stderr)
        return 2
    cmd = [PY, str(PKG / "scripts" / "run_amendment2.py"), run] + extra
    started, t0 = now(), time.time()
    rc = subprocess.call(cmd, cwd=str(PKG))
    run_dir = PKG / "results" / "extension" / run
    outputs = sorted(str(p.relative_to(PKG)) for p in run_dir.rglob("*") if p.is_file()) if run_dir.exists() else []
    receipts = sorted(str(p.relative_to(PKG)) for p in (PKG / "results" / "receipts").glob(f"{run}-*.json.gz"))
    record = {
        "ran": True,
        "command": "cd ../../toolkit && PRT_HEAVY_GB="
                   + os.environ.get("PRT_HEAVY_GB", "?") + " python3 -m prt heavy -- "
                   + " ".join([sys.executable, str(PKG / "scripts" / "launch_amendment2.py"), run] + extra),
        "runner_command": " ".join(cmd),
        "amendment": "AMENDMENT-2.md",
        "started": started, "finished": now(), "seconds": round(time.time() - t0, 1),
        "exit_code": rc,
        "outputs": outputs + receipts,
        "receipts": len(receipts),
    }
    if rc != 0:
        record["failure_kept"] = str(run_dir.relative_to(PKG))
    with open(out, "x") as f:
        json.dump(record, f, indent=1)
    print(json.dumps({k: v for k, v in record.items() if k != "outputs"}, indent=1))
    return rc


if __name__ == "__main__":
    sys.exit(main())

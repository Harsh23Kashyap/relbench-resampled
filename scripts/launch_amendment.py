"""Launch the amendment-1 runner once, keep one gzip receipt for the call, and record the run.

Usage: launch_amendment.py <run_name>   (a1-main, a1-rerun-1, ...)
Writes results/receipts/extension-<run_name>.json.gz and, for run 'a1-main', results/extension-run.json
(the failed sealed run's record was moved to results/extension-run-main-failed.json, see AMENDMENT-1.md).
Refuses to overwrite either file.
"""
import json
import os
import sys
import time
from datetime import datetime, timezone
from pathlib import Path

PKG = Path(__file__).resolve().parents[1]
sys.path.insert(0, "../../toolkit")
from prt import integrity  # noqa: E402

PY = os.environ.get("S302_PYTHON", str(PKG / "environment" / ".venv" / "bin" / "python"))


def now():
    return datetime.now(timezone.utc).astimezone().isoformat(timespec="seconds")


def main():
    if len(sys.argv) != 2:
        print(__doc__, file=sys.stderr)
        return 2
    run = sys.argv[1]
    out = PKG / "results" / ("extension-run.json" if run == "a1-main" else f"extension-run-{run}.json")
    if out.exists():
        print(f"{out} exists; refusing to overwrite", file=sys.stderr)
        return 2
    cmd = [PY, str(PKG / "scripts" / "run_extension_a1.py"), run]
    receipt_path = PKG / "results" / "receipts" / f"extension-{run}.json.gz"
    started = now()
    t0 = time.time()
    rec = integrity.run_with_receipt(cmd, str(receipt_path), cwd=str(PKG), timeout=None,
                                     inputs=[str(PKG / "results" / "freeze.json"), str(PKG / "results" / "amendment-1-freeze.json")])
    finished = now()
    run_dir = PKG / "results" / "extension" / run
    outputs = sorted(str(p.relative_to(PKG)) for p in run_dir.glob("*") if p.is_file()) if run_dir.exists() else []
    record = {
        "ran": True,
        "command": "cd ../../toolkit && PRT_HEAVY_GB=4 python3 -m prt heavy -- "
                   + " ".join([sys.executable, str(PKG / "scripts" / "launch_amendment.py"), run]),
        "runner_command": " ".join(cmd),
        "amendment": "AMENDMENT-1.md",
        "started": started, "finished": finished, "seconds": round(time.time() - t0, 1),
        "exit_code": rec["returncode"],
        "outputs": outputs + [str(receipt_path.relative_to(PKG))],
        "receipts": 1,
    }
    if rec["returncode"] != 0:
        record["failure_kept"] = str(run_dir.relative_to(PKG))
    with integrity.open_new(out) as f:
        json.dump(record, f, indent=1)
    print(json.dumps(record, indent=1))
    print(rec["stdout"][-4000:])
    print(rec["stderr"][-4000:], file=sys.stderr)
    return rec["returncode"] if rec["returncode"] is not None else 1


if __name__ == "__main__":
    sys.exit(main())

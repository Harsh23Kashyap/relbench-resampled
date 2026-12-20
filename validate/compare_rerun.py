"""Compare the clean rerun (results/extension/a1-rerun-1) with the amended run (results/extension/a1-main).

Rule from PROTOCOL.md, Rerun tolerance: same seeds, so every field of endpoints.json except timings must
match exactly, float fields to 1e-12; any difference is a non-match, reported and never retried.
Also compared: rescoring.json and input-check.json field by field, and the 49 draw files byte for byte.
Excluded: run.json "seconds" and progress.jsonl (timings and event order).

Writes results/rerun.json only when the rerun finished (its endpoints.json exists); otherwise it writes
results/logs/rerun-1-incomplete.json so an interrupted run is never recorded as a non-match.
Imports nothing from src/ or scripts/.
"""
import hashlib
import json
import sys
from datetime import datetime, timezone
from pathlib import Path

PKG = Path(__file__).resolve().parents[1]
A = PKG / "results" / "extension" / "a1-main"
B = PKG / "results" / "extension" / "a1-rerun-1"
TOL = 1e-12
CMD = ("cd ../../toolkit && PRT_HEAVY_GB=4 python3 -m prt heavy -- "
       "bash ./validate/clean_rerun.sh")


def sha(p):
    return hashlib.sha256(p.read_bytes()).hexdigest()


def diff(a, b, path, out):
    if isinstance(a, dict) and isinstance(b, dict):
        for k in sorted(set(a) | set(b)):
            if k not in a or k not in b:
                out.append(f"{path}/{k}: present in only one run")
            else:
                diff(a[k], b[k], f"{path}/{k}", out)
    elif isinstance(a, list) and isinstance(b, list):
        if len(a) != len(b):
            out.append(f"{path}: length {len(a)} vs {len(b)}")
        for i, (x, y) in enumerate(zip(a, b)):
            diff(x, y, f"{path}/{i}", out)
    elif isinstance(a, bool) or isinstance(b, bool) or not isinstance(a, (int, float)) or not isinstance(b, (int, float)):
        if a != b:
            out.append(f"{path}: {a!r} vs {b!r}")
    elif isinstance(a, int) and isinstance(b, int):
        if a != b:
            out.append(f"{path}: {a} vs {b}")
    elif not (abs(a - b) <= TOL or (a != a and b != b)):
        out.append(f"{path}: {a!r} vs {b!r}")


def main():
    run_rec = PKG / "results" / "extension-run-a1-rerun-1.json"
    if not (B / "endpoints.json").exists():
        rec = {"label": "clean rerun incomplete", "checked": datetime.now(timezone.utc).astimezone().isoformat(timespec="seconds"),
               "run_dir_exists": B.exists(), "launcher_record": run_rec.exists(),
               "launcher": json.loads(run_rec.read_text()) if run_rec.exists() else None}
        (PKG / "results" / "logs" / "rerun-1-incomplete.json").write_text(json.dumps(rec, indent=1))
        print("rerun incomplete; results/rerun.json not written")
        return 1
    out = PKG / "results" / "rerun.json"
    if out.exists():
        print("results/rerun.json exists; never rewritten", file=sys.stderr)
        return 2
    differences, compared = [], []
    for name in ("endpoints.json", "rescoring.json", "input-check.json"):
        diff(json.loads((A / name).read_text()), json.loads((B / name).read_text()), name, differences)
        compared.append(f"results/extension/a1-rerun-1/{name} (every field)")
    ra, rb = json.loads((A / "run.json").read_text()), json.loads((B / "run.json").read_text())
    for k in sorted((set(ra) | set(rb)) - {"seconds", "run"}):
        diff(ra.get(k), rb.get(k), f"run.json/{k}", differences)
    compared.append("run.json (all fields except seconds and run name)")
    na = sorted(p.name for p in A.glob("draws-*.npy"))
    nb = sorted(p.name for p in B.glob("draws-*.npy"))
    if na != nb:
        differences.append(f"draw file sets differ: {sorted(set(na) ^ set(nb))}")
    same = [n for n in na if n in nb and sha(A / n) == sha(B / n)]
    differences += [f"{n}: bytes differ" for n in na if n in nb and n not in same]
    compared.append(f"{len(na)} draw files byte for byte ({len(same)} identical)")
    launcher = json.loads(run_rec.read_text()) if run_rec.exists() else {}
    build_log = PKG / "results" / "logs" / "rerun-1-build.log"
    rec = {
        "label": "clean rerun",
        "environment": "fresh venv .venv-rerun-1 built by uv sync --frozen from environment/uv.lock with UV_NO_CACHE=1 and "
                       "--no-cache; PYTHONDONTWRITEBYTECODE=1 and an empty PYTHONPYCACHEPREFIX so no earlier bytecode is read; "
                       "new run directory results/extension/a1-rerun-1; inputs re-read from the hash-locked cache files",
        "commands": [CMD, launcher.get("runner_command", "")],
        "compared_against": "results/extension/a1-main",
        "compared": compared,
        "excluded_fields": ["run.json seconds", "run.json run", "progress.jsonl (timings)"],
        "tolerances": {"floats": TOL, "integers, strings, booleans": "exact", "draw files": "sha256 equal"},
        "rerun_exit_code": launcher.get("exit_code"),
        "rerun_seconds": launcher.get("seconds"),
        "build_log": str(build_log.relative_to(PKG)) if build_log.exists() else None,
        "primary_main": json.loads((A / "endpoints.json").read_text())["primary"],
        "primary_rerun": json.loads((B / "endpoints.json").read_text())["primary"],
        "matched": not differences and launcher.get("exit_code") == 0,
        "differences": differences[:200],
        "n_differences": len(differences),
    }
    with open(out, "x") as f:
        json.dump(rec, f, indent=1)
    print(json.dumps({k: rec[k] for k in ("matched", "n_differences", "primary_main", "primary_rerun")}, indent=1))
    return 0 if rec["matched"] else 1


if __name__ == "__main__":
    sys.exit(main())

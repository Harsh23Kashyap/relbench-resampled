"""Download the evaluation inputs into the shared cache and record their sha256.

Inputs: the hosted RelBench v1 test labels (dataset and task manifests plus test.parquet)
at a pinned Hugging Face revision, and every classification-board prediction zip linked
from the public submission issues of the 28 leaderboard entries that cover all 12 tasks.
Issue pages are read as HTML, not through the rate-limited GitHub API.

Writes environment/inputs.lock.json. Re-running skips files already present and only
re-hashes them.
"""
import hashlib
import json
import re
import sys
import time
import urllib.request
from pathlib import Path

PKG = Path(__file__).resolve().parents[1]
CACHE = Path("../../cache/datasets")
LABELS = CACHE / "relbench-v1-eval"
SUBS = CACHE / "relbench-submissions"
RELBENCH = Path("../../cache/src/stanford-star__relbench")
HF_REPO = "stanford-star/relbench-v1"
HF_REV = "21d7284df2a9621c71f21bc4a1a30b7e8effb8dd"
TASKS = [
    "rel-amazon/user-churn", "rel-amazon/item-churn", "rel-avito/user-visits", "rel-avito/user-clicks",
    "rel-event/user-repeat", "rel-event/user-ignore", "rel-f1/driver-dnf", "rel-f1/driver-top3",
    "rel-hm/user-churn", "rel-stack/user-engagement", "rel-stack/user-badge", "rel-trial/study-outcome",
]
ZIP_RE = re.compile(r"https://(?:github\.com/user-attachments/files/\d+/[A-Za-z0-9._\-%]+\.zip"
                    r"|huggingface\.co/datasets/[A-Za-z0-9._\-]+/[A-Za-z0-9._\-]+/resolve/[0-9a-f]{40}/[A-Za-z0-9._\-/]+?\.zip)")
UA = {"User-Agent": "python-urllib/3 (research re-scoring)"}


def sha256(path):
    h = hashlib.sha256()
    with open(path, "rb") as f:
        while block := f.read(1 << 20):
            h.update(block)
    return h.hexdigest()


def get(url, dest, tries=3):
    dest.parent.mkdir(parents=True, exist_ok=True)
    if dest.exists() and dest.stat().st_size > 0:
        return
    for attempt in range(tries):
        try:
            with urllib.request.urlopen(urllib.request.Request(url, headers=UA), timeout=120) as r:
                data = r.read()
            tmp = dest.with_suffix(dest.suffix + ".part")
            tmp.write_bytes(data)
            tmp.rename(dest)
            return
        except Exception as exc:
            if attempt == tries - 1:
                raise RuntimeError(f"{url}: {exc}") from exc
            time.sleep(3 * (attempt + 1))


def main():
    lock = {"hf_repo": HF_REPO, "hf_revision": HF_REV, "labels": {}, "submissions": {}}
    base = f"https://huggingface.co/datasets/{HF_REPO}/resolve/{HF_REV}"
    for ds in sorted({t.split("/")[0] for t in TASKS}):
        rel = f"{ds}/manifest.yaml"
        get(f"{base}/{rel}", LABELS / rel)
        lock["labels"][rel] = sha256(LABELS / rel)
    for t in TASKS:
        ds, name = t.split("/")
        for fn in ("manifest.yaml", "test.parquet"):
            rel = f"{ds}/tasks/{name}/{fn}"
            get(f"{base}/{rel}", LABELS / rel)
            lock["labels"][rel] = sha256(LABELS / rel)

    board = json.loads((RELBENCH / "leaderboard" / "leaderboard.json").read_text())
    full = [e for e in board if (e["boards"].get("binary_classification") or {}).get("cov") == 1.0]
    for e in full:
        issue = e["issue"]
        html_path = SUBS / "issues" / f"{issue}.html"
        get(f"https://github.com/stanford-star/relbench/issues/{issue}", html_path)
        urls = sorted(set(ZIP_RE.findall(html_path.read_text(errors="replace"))))
        cands = [u for u in urls if "regress" not in u.lower() and "recommend" not in u.lower()]
        files = []
        for u in cands:
            dest = SUBS / f"issue{issue}-{u.rsplit('/', 1)[1]}"
            get(u, dest)
            files.append({"url": u, "file": dest.name, "sha256": sha256(dest), "bytes": dest.stat().st_size})
        lock["submissions"][str(issue)] = {"name": e["name"], "in_context": e["in_context"], "candidates": files,
                                           "issue_html_sha256": sha256(html_path)}
        print(issue, e["name"], len(files), flush=True)
    lock["relbench_commit"] = "19d501374de5468567066bea08ec15320f8f07ae"
    lock["leaderboard_json_sha256"] = sha256(RELBENCH / "leaderboard" / "leaderboard.json")
    out = PKG / "environment" / "inputs.lock.json"
    out.write_text(json.dumps(lock, indent=1, sort_keys=True) + "\n")
    print("wrote", out)
    return 0


if __name__ == "__main__":
    sys.exit(main())

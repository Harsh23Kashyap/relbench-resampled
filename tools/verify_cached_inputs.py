"""Compare a RelBench cache with the committed input lock without writing either."""
import argparse
import hashlib
import json
from pathlib import Path


def digest(path):
    h = hashlib.sha256()
    with path.open("rb") as stream:
        for block in iter(lambda: stream.read(1024 * 1024), b""):
            h.update(block)
    return h.hexdigest()


def check_cache(lock, cache):
    """Return one record per pinned input, including missing or changed files."""
    datasets = cache / "datasets"
    submissions = datasets / "relbench-submissions"
    expected = [
        (datasets / "relbench-v1-eval" / name, sha)
        for name, sha in lock["labels"].items()
    ]
    expected.append((
        cache / "src" / "stanford-star__relbench" / "leaderboard" / "leaderboard.json",
        lock["leaderboard_json_sha256"],
    ))
    for issue, entry in lock["submissions"].items():
        expected.append((submissions / "issues" / f"{issue}.html", entry["issue_html_sha256"]))
        expected.extend((submissions / item["file"], item["sha256"]) for item in entry["candidates"])
    records = []
    for path, wanted in expected:
        # The lock is an input, so reject paths that escape the cache.
        if not path.resolve().is_relative_to(cache.resolve()):
            records.append({"path": str(path), "status": "outside_cache"})
        elif not path.is_file():
            records.append({"path": str(path), "status": "missing"})
        else:
            actual = digest(path)
            records.append({"path": str(path), "status": "ok" if actual == wanted else "changed",
                            "expected": wanted, "actual": actual})
    return records


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--cache", type=Path, required=True, help="Cache directory containing datasets/ and src/")
    args = parser.parse_args()
    lock_path = Path(__file__).resolve().parents[1] / "environment" / "inputs.lock.json"
    records = check_cache(json.loads(lock_path.read_text()), args.cache)
    failures = [record for record in records if record["status"] != "ok"]
    print(json.dumps({"checked": len(records), "failures": failures}, indent=2))
    return 1 if failures else 0


if __name__ == "__main__":
    raise SystemExit(main())

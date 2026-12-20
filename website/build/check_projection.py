"""Compare every field in dist/data.json back to claims.json and results/. Exit 1 on any difference."""
import hashlib
import json
import os
import sys

sys.path.insert(0, os.path.dirname(__file__))
from project_data import PKG, project  # noqa: E402

DIST = os.path.join(os.path.dirname(__file__), "..", "dist", "data.json")


def main():
    built = json.load(open(DIST))
    fresh = project()  # re-derives every field from claims.json and results/ with all its asserts
    problems = []
    claims = {c["id"]: c for c in json.load(open(os.path.join(PKG, "claims.json")))["claims"]}
    for c in built["claims"]:
        src = claims.get(c["id"])
        if not src:
            problems.append(f"claim {c['id']} not in claims.json")
        elif src["text"] != c["text"] or src["display_values"] != c["display_values"]:
            problems.append(f"claim {c['id']} differs from claims.json")
    for key in sorted(set(built) | set(fresh)):
        if built.get(key) != fresh.get(key):
            problems.append(f"field {key} differs from the results")
    body = json.dumps({k: v for k, v in built.items() if k != "data_sha256"}, sort_keys=True)
    if hashlib.sha256(body.encode()).hexdigest() != built.get("data_sha256"):
        problems.append("data_sha256 does not match the body")
    for p in problems:
        print("FAIL", p)
    print("projection check", "FAIL" if problems else "PASS", f"({len(built['entries'])} entries, {len(built['gaps'])} gaps, {len(built['claims'])} claims)")
    sys.exit(1 if problems else 0)


if __name__ == "__main__":
    main()

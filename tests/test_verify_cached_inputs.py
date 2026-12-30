import hashlib
import importlib.util
from pathlib import Path
import tempfile
import unittest

SPEC = importlib.util.spec_from_file_location(
    "verify_cached_inputs", Path(__file__).resolve().parents[1] / "tools" / "verify_cached_inputs.py"
)
MODULE = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(MODULE)


class CacheVerificationTests(unittest.TestCase):
    def test_cache_is_checked_without_modification(self):
        with tempfile.TemporaryDirectory() as tmp:
            cache = Path(tmp)
            content = b"pinned input"
            sha = hashlib.sha256(content).hexdigest()
            lock = {
                "labels": {"dataset/manifest.yaml": sha},
                "leaderboard_json_sha256": sha,
                "submissions": {"12": {"issue_html_sha256": sha,
                                       "candidates": [{"file": "submission.zip", "sha256": sha}]}},
            }
            paths = [
                cache / "datasets/relbench-v1-eval/dataset/manifest.yaml",
                cache / "src/stanford-star__relbench/leaderboard/leaderboard.json",
                cache / "datasets/relbench-submissions/issues/12.html",
                cache / "datasets/relbench-submissions/submission.zip",
            ]
            for path in paths:
                path.parent.mkdir(parents=True, exist_ok=True)
                path.write_bytes(content)
            self.assertEqual([r["status"] for r in MODULE.check_cache(lock, cache)], ["ok"] * 4)
            paths[0].write_bytes(b"changed")
            paths[2].unlink()
            self.assertEqual([r["status"] for r in MODULE.check_cache(lock, cache)],
                             ["changed", "ok", "missing", "ok"])
            self.assertEqual(paths[0].read_bytes(), b"changed")
            self.assertFalse(paths[2].exists())


if __name__ == "__main__":
    unittest.main()

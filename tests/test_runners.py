import json
import subprocess
import sys
from pathlib import Path

PKG = Path(__file__).resolve().parents[1]


def test_extension_refuses_without_matching_seal(tmp_path):
    seal = PKG / "results" / "freeze.json"
    if not seal.exists():
        proc = subprocess.run([sys.executable, str(PKG / "scripts" / "run_extension.py"), "never-created"],
                              capture_output=True, text=True)
        assert proc.returncode != 0
        assert not (PKG / "results" / "extension" / "never-created").exists()


def test_extension_refuses_existing_run_dir():
    src = (PKG / "scripts" / "run_extension.py").read_text()
    assert "refusing to overwrite" in src and "check_seal" in src
    assert src.index("check_seal") < src.index("run_dir.mkdir")


def test_bootstrap_writes_are_exclusive():
    for name in ("run_extension.py", "run_baseline.py", "power_check.py"):
        src = (PKG / "scripts" / name).read_text()
        assert "open_new" in src and "refusing to overwrite" in src

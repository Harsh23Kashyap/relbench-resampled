# Tests

The historical suite covers AUROC, endpoint logic, temporary seal/hash guards, an amended runner on generated inputs and the AMENDMENT-2 parser/summary. Original logs record 22 tests for AMENDMENT-1 and four additional AMENDMENT-2 tests. Those are historical results, not a new full-suite pass.

After setting up the board environment, the full suite is invoked from the package root with `PYTHONPATH=vendor environment/.venv/bin/python -m pytest -q tests`. It includes generated synthetic examples, resampling and a test that reads the unshipped external cache. It is not a prerequisite for building the website from saved data.

The latest documentation review ran only these eight deterministic tests in its existing Python environment:

```sh
PYTHONPATH=vendor PYTHONDONTWRITEBYTECODE=1 PYTEST_DISABLE_PLUGIN_AUTOLOAD=1 \
python3 -m pytest -q -p no:cacheprovider \
  tests/test_amendment2.py::test_parse_seeds \
  tests/test_amendment2.py::test_parse_metrics_numpy_repr \
  tests/test_analysis.py::test_board_order_breaks_ties_by_issue \
  tests/test_analysis.py::test_band_boundaries \
  tests/test_analysis.py::test_holm_step_down \
  tests/test_extension_logic.py::test_seal_problems_missing_and_tampered \
  tests/test_extension_logic.py::test_hash_mismatches_flags_changed_and_missing \
  tests/test_amendment_runner.py::test_amendment_seal_is_required
```

All eight pass. This does not verify the frozen dependency environment, external data, training, resampling or the entire suite. Original test code and scientific seals remain unchanged.

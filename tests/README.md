# tests

pytest suite for src/s302 and the runners: AUROC against sklearn, endpoint logic on fixtures, the seal refusal path and an end-to-end amendment run on synthetic inputs. Run `environment/.venv/bin/python -m pytest -q tests` from the package folder (22 of 22 passed on 15 Dec 2026, results/logs/pytest-amendment-1.log). `test_amendment2.py` covers the AMENDMENT-2 runner and summary on fixtures (4 of 4 passed, results/logs/pytest-amendment-2.log); it is sealed with AMENDMENT-2.

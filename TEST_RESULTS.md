# TEST RESULTS

## 2026-12-10 — reference kernel v0.1 (Python)
Command: `python3 -m pytest tests -q` (or `python3 tests/test_sim.py`)
Result: see latest run in CHANGELOG. Covers:
- T-A offensive → capture + event
- T-B commander death → succession, no resurrection
- T-C 10-day off-screen progression, deterministic under fixed seed
- T-H save/load round-trip, event seq idempotent

## Template for runtime tests
| Test | Build | Steps | Expected | Actual | Verdict |
|---|---|---|---|---|---|

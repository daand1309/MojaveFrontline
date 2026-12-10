# TEST RESULTS

## 2026-12-10 — reference kernel v0.1 (Python)
Command: `cd MOJAVE_FRONTLINES && python3 -m unittest discover -s tests`
Result: **9 passed, 0 failed** (0.02 s). Covers:
- T-A offensive → capture + event
- T-B commander death → succession, no resurrection
- T-C 10-day off-screen progression, deterministic under fixed seed
- T-H save/load round-trip, event seq idempotent

## Template for runtime tests
| Test | Build | Steps | Expected | Actual | Verdict |
|---|---|---|---|---|---|

## 2026-12-10 — reference kernel after logic fixes
`python3 -m unittest discover -s tests`: **14 passed**. 50 seeds x 180 days: ~93 conquests per campaign (before
the fixes also ~93).
In-game runtime tests: **none run.**

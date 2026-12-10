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

## 2026-12-10 — runtime probe, part 1 (in game, run by the user)
xNVSE 6.4.9 + JIP LN 57.30 under GE-Proton: Script Runner compiled `ln_mf_probe.txt` with no errors; new game wrote
`probe load count 1` to `mf_probe.log`. Part 2: after save, relaunch and load, the log shows `probe load count 2`, and the `.nvse` co-save holds the
variable. **Persistence across save/load works.** Not tested: loading an older save, main-loop callback.

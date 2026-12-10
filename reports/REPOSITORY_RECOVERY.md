# Repository recovery — 2026-12-10, Claude Sonnet 5.5

## Found
- `main` at `e46c61e`; `master` one commit ahead (`f684d0b`, `ENGINE_SCRIPTING_NOTES.md`), never merged into
  `main`. It is included in `manager/claude-sonnet-development`.
- 9 tests passed as recorded.

## Previous orchestration
- T-001..T-003 were recorded as running/queued; none of their reports exist. T-004, T-005 never started.
- The delegation tool ignored model choice (D-009). The engine notes are the one recovered result.
- All of those tasks are now closed or reopened in `AGENT_TASKS.md`; none were blindly restarted.

## Wrong or outdated claims corrected
- Papyrus runtime (D-010). Missing game and ESM: both exist on this machine.
- All 25 faction FormIDs in `sim/data.py` resolve to matching FACT records (`tools/esm.py`).
- Kernel bugs: assault on non-owner (the old Test A did exactly that), double-committed strength, watched battles
  auto-resolving, broken chain of command after succession, quest characters dying off-screen, one test that
  asserted nothing.

# PROJECT STATUS — MOJAVE FRONTLINES

**Updated:** 2026-12-10 · **Branch:** `manager/claude-sonnet-development` · **Stage:** Phase 0, closing

## Done
- Repository recovered (`reports/REPOSITORY_RECOVERY.md`); Papyrus plan superseded (D-010).
- Reference kernel logic fixes; 14 tests pass. Faction FormIDs verified against the ESM.
- Runtime path read from xNVSE/JIP source; probe script written.

## Not done
- Proven in game: Script Runner and aux-variable persistence. No runtime kernel, world objects or UI yet.
- Decomp capability audit, route atlas, mod survey, independent review.

## Known problems
- Territory ping-pongs (R-13, T-008). Existed before this session.
- Protected-commander list is provisional (D-012).

## Next
1. War slice runs in game (confirmed). Next: show soldiers where regions are held and fought over.
- Dashboard plots 50 locations from a user-supplied faction map (`tools/atlas.py`); only 10 are simulated.
2. Occupation lock is in; ~65 conquests per 180 days is still high.
3. Port supply, morale and commanders.

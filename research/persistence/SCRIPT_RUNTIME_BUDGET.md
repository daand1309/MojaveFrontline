# FNV script runtime budget (replaces the Papyrus report, T-003)

2026-12-10. **No timings exist yet.** Nothing below is measured.

Facts: script locals are doubles, saved only when non-zero (`ENGINE_SCRIPTING_NOTES.md` §3). Aux variables are
held by JIP and saved in the co-save. Script Runner file limit 256 KiB.

Upper bound of the planned state (design caps): 200 regions x ~10 fields, 120 commanders x ~12, 256 events x ~6,
about 5,000 values. Current dataset (10 regions, 32 commanders) is under 1,000.

Plan, to be confirmed in game: work only on a 6-game-hour step; spread one step over several main-loop calls;
cap catch-up steps after long waits; never scan actors per frame.

To measure first: ms per step at current dataset size, co-save size growth, load time.

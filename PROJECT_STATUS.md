# PROJECT STATUS — MOJAVE FRONTLINES

**Stage:** Phase 0 (Reconnaissance) — ~85% complete
**Updated:** 2026-12-10
**Latest validated build:** none (no runtime build required yet; reference simulation passing tests)
**Next checkpoint:** CP-002 — Phase 0 exit review

## Completed
- Environment capability audit (providers, subagent support, scheduling).
- Engine research baseline: faction/reputation/encounter-zone ownership model documented from the
  fnv_decomp tree (see `research/factions/LORE.md`).
- Mojave faction atlas: 68 core FACT IDs, 13 reputation meters and thresholds, 88 controlled
  marked locations classified by controller.
- Project scaffold, control documentation, decision log, risk register.
- Reference simulation kernel (Python) implementing the authoritative state model:
  factions, regions, control, operations, battles, commanders, succession, event ledger,
  versioned save/load, deterministic RNG. Unit tests passing (see TEST_RESULTS.md).

## Active
- Phase 0 research: xNVSE/JIP capability audit (T-001) and warfare-mod survey (T-002) running;
  Papyrus performance audit (T-003) queued behind the 2-subagent concurrency limit.
- `research/PHASE0_REPORT.md` written: feasibility verdict per subsystem, integration decision,
  and the finding that the strategic map UI is the largest hidden cost (defer to Phase 6).
- Architecture freeze candidate v0.1 (MASTER_ARCHITECTURE.md) awaiting review.

## Not started
- GECK plugin (.esp) authoring; region trigger volumes; marker/phase sets.
- Papyrus implementation of the runtime kernel.
- UI (Mojave Intelligence Network).

## Critical blockers
- **No game installation in this environment.** Runtime validation (in-game, GECK, xNVSE) cannot
  happen here. All runtime code must be authored blind and validated by the user on a Windows
  machine, or on a machine with FNV + GECK + xNVSE.
- No `FalloutNV.esm` access → cell ownership / ECZN owners / patrol markers still unknown.

## Next priorities
1. Close Phase 0: freeze architecture v0.1 and the region/faction dataset.
2. Build the Papyrus kernel (state store + tick scheduler + battle resolver) as a standalone .esp
   with a debug terminal harness.
3. Produce the region trigger/marker authoring spec for GECK.

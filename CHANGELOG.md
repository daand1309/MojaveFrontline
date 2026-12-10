# CHANGELOG

## 2026-12-10 — v0.0.1 bootstrap
- Project scaffold, control documentation, decision log, risk register.
- Engine/faction research consolidated from `fnv_decomp` + wiki (`research/factions/LORE.md`).
- Reference simulation kernel v0.1 with deterministic RNG, bounded state, save/load.
- Three research tasks delegated (T-001..T-003); model routing found unsupported (D-009).
- Phase 0 report written; kernel balance iterated (feasibility filter, staged conquest, control normalisation,
  manpower attrition, aggression trait). 180-day demo: 373 events, NCR/Legion stalemate, House ascendant.

## 2026-12-10 — Claude Sonnet 5.5 takeover
- Kernel: owner-only assaults, no double-committed strength, watched battles wait and persist, succession keeps
  the chain of command, defender collapse, protected quest characters. Tests 9 -> 14.
- Added `tools/esm.py`, `runtime/` probe, NVSE audit, script budget, recovery report.
- Architecture: Papyrus replaced by FNV script + xNVSE + JIP LN (D-010..D-013).
- War slice generated for the game (markers, pop-ups, F10 report), browser debug dashboard, occupation lock.

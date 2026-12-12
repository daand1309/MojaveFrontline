# CHANGELOG

## 2026-12-12 — physical-site to strategic-region crosswalk
- Added a versioned JSON catalog assigning all 61 physical site names to the 10 strategic regions.
- Each strategic region has one named anchor; other assignments are provisional pending authored boundary data.
- Added a Python validation adapter and coverage/anchor tests. No ownership, runtime snapshot, or simulation-state behavior changed.
- Haiku design review recommends exposing this as static map catalog metadata, keeping `/state` site-indexed and unchanged, and never merging game state with a reference simulation.

## 2026-12-12 — occupation balance (reference simulation)
- Increased the post-capture re-assault lock from 7 to 14 in-game days.
- Added a 20% committed-strength cost when an operation captures a region.
- Regenerated the runtime files to use the 14-day lock; strength-cost parity remains unverified in game.
- Added regressions for occupation-cost accounting and lock expiry; all 102 tests pass.
- 50-seed × 180-day Python run: median captures fell from 65 (7-day lock only) to 45; median final NCR/Legion holdings each 3/10.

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

# CHANGELOG

## 2026-12-14 — enemy memory, first slice (directive 14)
- A company remembers its soldiers and lieutenants the Courier killed (JIP `GetKiller`), calls recruits to the place, and keeps the count in the save and the F8 log.
- Headless only: 126 tests pass. `GetKiller` and these scripts have not been compiled or run in game.

## 2026-12-14 — named successors (directive 13.2-13.3)
- A dead colonel or captain is replaced by a named living officer after three days, with their own skill; F8's log and the operations log name them. Kept in the save.
- Headless only: 122 tests pass. Not compiled or seen in game.

## 2026-12-14 — audit fixes (`reports/AUDIT_2026-12-14.md`)
- Legate Lanius's main host now takes no order but an attack, so it no longer spends the Legion's shared stores on itself.
- A script group that fails to load now says so on screen (the only transient message), and every load is marked with the game day in `mf_load.log`.
- The reference model keeps every marching operation instead of only the newest 16.
- Headless only: 117 tests pass. Not installed or seen in game.

## 2026-12-13 — intelligence, officers, Lanius and Vulpes
- NCR and Legion commanders act on scouted garrisons, not true ones.
- Colonels have ambition, duty and loyalty: they may attack without leave, refuse or delay orders, and Legion branches compete for Caesar's favour.
- Legate Lanius commands the main host and attacks only Hoover Dam; Vulpes's frumentarii report NCR road places.

## 2026-12-12 — route runtime feedback away from transient notifications
- Removed routine `MessageExAlt` calls from generated scripts. Startup, phase transitions, captures, orders, F7/F8/F10 details, loader outcomes, and officer-plugin warnings now go to durable files; F10's deliberate summary modal remains.
- Replaced the MCM's misleading notification toggle with a disabled `War event logs` reference, and documented the log files.
- Regenerated and deployed all 212 NVSE runtime files to the game install after confirming Fallout New Vegas was closed; installed hashes match the generated source.
- All 112 tests pass and `python tools/gen_runtime.py --check` reports 212 generated files in sync. New runtime still needs an in-game restart/load pass; no claims of visual verification yet.

## 2026-12-12 — generator verification and physical-map audit fixes
- Implemented a non-mutating `tools/gen_runtime.py --check`; it now reports missing or stale generated scripts and exits nonzero, instead of overwriting files.
- The shared site map adds reciprocal links between The Strip (site 6) and the four casino sites, and between Freeside's East Gate (site 35) and its three appended sites. This changes adjacency/routes/attack options after script reinstall; regression tests now assert those links. Not validated in-game.
- Audited discrepancy remains open: the Python strategic engine charges the 20% occupation cost, while the generated game runtime carries the 14-day lock but not that cost.

## 2026-12-12 — read-only live-map catalog foundation
- Added a stable, versioned `/catalog` endpoint for physical sites, strategic regions, faction colors, and reference command metadata; `/state` remains site-indexed and unchanged.
- Added a read-only map UI that distinguishes game snapshot values from provisional/reference metadata. Malformed partial snapshot records are skipped.
- Map server defaults to port 8766 to avoid the dashboard's 8765 default; override with `MF_MAP_PORT` or the optional port argument. The supplied launcher attachment targets another checkout; direct invocation is documented in `PROJECT_STATUS.md`.
- Focused and full Python tests pass; generated runtime remains in sync. Not compiled or validated in game.

## 2026-12-12 — physical-site to strategic-region crosswalk
- Added a versioned JSON catalog assigning all 61 physical site names to the 10 strategic regions.
- Each strategic region has one named anchor; other assignments are provisional pending authored boundary data.
- Added a Python validation adapter and coverage/anchor tests. No ownership, runtime snapshot, or simulation-state behavior changed.
- Implemented the design recommendation as static map catalog metadata: `/state` remains site-indexed and live snapshot state is not merged with reference-model metadata.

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

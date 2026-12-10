# MASTER ROADMAP

Phase 0 — Reconnaissance            [in progress]
Phase 1 — Core foundation           [next]
Phase 2 — Playable warfare prototype
Phase 3 — Command and Nemesis
Phase 4 — Full Mojave war
Phase 5 — World transformation
Phase 6 — Intelligence UI
Phase 7 — Final integration

## Phase 0 exit criteria
- [x] Engine control model documented (6 layers, addresses).
- [x] Faction dataset (68 FACT IDs) + reputation thresholds.
- [x] Region hypothesis (10 regions) + controller classification for 88 locations.
- [x] xNVSE/JIP facts for persistence and loading (from source, 2026-12-10).
- [ ] Warfare-mod survey (delegated).
- [ ] Script runtime budget (`research/persistence/SCRIPT_RUNTIME_BUDGET.md`, needs in-game timing).
- [ ] Architecture v0.1 reviewed and frozen.
- [ ] Risk register reviewed.

## Phase 1 — Core foundation (definition of done)
1. Aux-variable state store with save/load round-trip proven in game (probe in `runtime/`).
2. Tick scheduler with 6h cadence and a debug terminal (holotape or terminal) to dump state.
3. Faction + region registries populated from the dataset.
4. Event ledger with bounded ring buffer and reload idempotence.
5. Diagnostics: `MF_Doctor` prints version, counts, last tick, errors.

## Phase 2 — Prototype (definition of done)
NCR, Legion + one local (Great Khans) across 4 connected regions (Primm corridor, Nipton,
Forlorn Hope/Nelson, Red Rock). One on-screen skirmish, one off-screen battle, one conquest,
one commander death, one succession, visible banner change.

## Phase 3–7
See MASTER_ARCHITECTURE.md §2 and the directive's phase list; each phase gets a plan file in
`architecture/` before implementation.

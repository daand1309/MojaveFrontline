# MASTER ROADMAP

Status against the 2026-12-12 overhaul directive: Phase 0 audit is documented but still has open validation items. Phase 1 has partial Python/runtime foundations; it is not complete. The phase names below are the earlier project roadmap and are superseded by the directive's implementation phases for planning.

Phase 0 — Reconnaissance            [audit documented; validation open]
Phase 1 — Core foundation           [in progress]
Phase 2 — Playable warfare prototype [partial; not a complete vertical slice]
Phase 3 — Command and Nemesis        [backlog]
Phase 4 — Full Mojave war            [backlog]
Phase 5 — World transformation       [backlog]
Phase 6 — Intelligence UI            [partial]
Phase 7 — Final integration          [backlog]

## Phase 0 exit criteria
- [x] Engine control model documented (6 layers, addresses).
- [x] Faction dataset (68 FACT IDs) + reputation thresholds.
- [x] Region hypothesis (10 regions) + controller classification for 88 locations.
- [x] xNVSE/JIP facts for persistence and loading (from source, 2026-12-10).
- [ ] Warfare-mod survey (delegated).
- [ ] Script runtime budget (`research/persistence/SCRIPT_RUNTIME_BUDGET.md`, needs in-game timing).
- [ ] Architecture v0.1 reviewed and frozen.
- [ ] Risk register reviewed.

## Phase 1 — Core foundation (superseded definition of done)
This earlier checklist is retained as historical context; use the directive's Phase 1 acceptance requirements and `MASTER_ARCHITECTURE.md` for current scope. Implemented foundations include a Python faction registry, versioned runtime aux-variable state, 6-hour callback probe, shared 61-site map adapter, and a validated but partly provisional site-to-strategic-region crosswalk. Still missing: authoritative doctrine/module/project schemas, state adapters across engine/command/runtime, damage/history model, quest-observation model, migrations with rollback protection, and full save migration validation.

## Phase 2 — Prototype (definition of done)
NCR, Legion + one local (Great Khans) across 4 connected regions (Primm corridor, Nipton,
Forlorn Hope/Nelson, Red Rock). One on-screen skirmish, one off-screen battle, one conquest,
one commander death, one succession, visible banner change.

## Phase 3–7
See MASTER_ARCHITECTURE.md §2 and the directive's phase list; each phase gets a plan file in
`architecture/` before implementation.

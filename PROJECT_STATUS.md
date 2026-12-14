# PROJECT STATUS — MOJAVE FRONTLINES

**Updated:** 2026-12-14 · **Branch:** `manager/claude-sonnet-development` · Latest audit and backlog: `reports/AUDIT_2026-12-14.md`

Evidence levels used everywhere: planned · designed · Python-tested · generated · headless-tested (`tests/obscript.py`) · compiled in game (mf_load.log) · seen in game · user-confirmed.

## Confirmed by the user in game
War runs (ticks, report, F7/F10/F11); MCM page (Raids, Quiet, etc.).

Game logs of 2026-12-12 (not a visual check): every script group compiled, the war reached tick 13 and an officer acted on
his own. That installed build has intel and officer loyalty but not Lanius, Vulpes or the 2026-12-14 fixes.

## Installed, NOT yet seen in game
Soldiers and rings at companies, indoor captains, Legion decani, officer hunters, checkpoints.

## Added this session (Python/headless only)
- `sim/geography.py`: shared physical-map adapter for the 54 authored sites plus 7 appended Strip/Freeside sites. Runtime generation and the command simulation now see the same 61-site inventory, indices, and reciprocal adjacency; all 61 sites are assigned to NCR command regions.
- `research/geography/site_strategic_regions.json` + `sim/site_regions.py`: versioned, validated, name-keyed mapping from all 61 physical sites to the 10 strategic regions. Each region has a named anchor; the remaining 51 assignments are explicitly provisional because no authored strategic-region boundaries exist. This does not unify ownership or simulation state.
- `tools/map_server.py`: read-only `/catalog` serves stable, versioned physical-site/faction/command/strategic-region metadata; `/state` retains the site-indexed game snapshot contract. Browser tooltips label game values as debug snapshots and command/region data as reference metadata. Python-tested only, not checked against a running save. Defaults to port 8766 (`MF_MAP_PORT` or second CLI argument overrides it) to avoid `tools/dashboard.py`'s 8765 default. The supplied launcher attachment points to another checkout; no in-repository launcher was found.
- `sim/sites.py`: type and starting development level for all 61 places (mod interpretation, not canon).
- Save migration: the `_MF_Ver` bump no longer restarts the war. Only a save with no version initialises. Not yet tried on a copied save in game.

- NCR and Legion raise development levels with surplus supplies (`build_N`); 20-seed check shows no change to who holds what.
- Per-site state in the runtime: development, condition, capture count (`mf/sites.txt`); set once, never overwrites an existing campaign. Headless-tested only, not installed.

- NCR Logistics Corps: a rule, not units. Convoys (`_MF_Lcl` lost, 0-12) are destroyed by road raids and the Nipton/Novac gauntlet and replaced by the McCarran depot; each loss cuts NCR deliveries 4%. Headless-tested only.

- Logistics Corps wagons: up to 6 NVWoodCart statics (game form 10A713) with NCR Trooper drivers around Camp McCarran (`tools/depot.py`); groups of two disappear as convoys are lost. Layout fitted to meshes; not generated into the game or seen there.

- Soldier pool: generic soldiers (company guards, Legion decani, depot drivers) exist only for places within 9000 units of the player (+2500 once in), at most 40 alive at once, checked every 300 frames (`pool_main`, `ln_mf_pool.txt`). Named officers are never pooled. Dead soldiers return when a place streams back in. Headless text-tested only; GetInWorldspace/GetDistance behaviour unverified in game.

- F8 shows the chain of command in game: one line per command (colonel, captains, places) with the number of officers currently short. A message readout, not a graphic. Not seen in game.

- Soldiers live offscreen: how many of a place's men appear equals its war garrison share (`_MF_G`), so raids, assaults and captures kill them while you are away; soldiers killed while a place is loaded are taken off its garrison when it is cleared. Which individuals die is by order, not tracked per person. Named officers stay persistent and are killed offscreen by the hunters. Headless text-tested only.

- Intel: NCR and Legion commanders act on scouted garrisons, not true ones (headless only; see COMMAND_AI.md).
- Minor factions in the war: Khans, Powder Gangers, Fiends attack; Boomers shell, Black Mountain raids, Followers mend; the rest defend only (see TEST_RESULTS.md). Headless only.

- The Strip and Freeside: 7 places and 5 factions (Omertas, White Glove, Chairmen, Kings, Van Graffs) added; they act as themselves (skim, arms contracts, security, patronage, patrols) and have 17 pooled guards at their doors (mesh-fitted, unseen in game). Headless only.

- Officers have ambition, duty and loyalty; Legate Lanius commands the main host (attacks on Hoover Dam only) and Vulpes's frumentarii scout the NCR road. Headless-tested; see COMMAND_AI.md.
- Named successors replace dead colonels and captains (see COMMAND_AI.md). Headless only.
- Enemy memory: companies remember Courier kills and reinforce (see COMMAND_AI.md). Headless only.
- Capture cost: the game loses 10-30% of the attacking men when a place is taken; the reference model charges combat losses plus 20%. Deliberately left as is.

## Not built (see backlog)
The faction registry exists in `sim/registry.py`, but is not yet authoritative across the reference models and runtime. Doctrine schema/adapters, unified simulation state, quest observer, alliances, heavy units, minor-faction infrastructure, full networks, civilians, and UI beyond the report remain incomplete. The 2026-12-12 audit (`reports/AUDIT_2026-12-12.md`) records the model-parity, occupation-cost, supply, succession, bounds, faction-projection, construction-balance, quest-validation, and save-migration gaps; these are not implied complete by the passing Python tests. The site-to-strategic-region crosswalk exists but its provisional assignments need review against authored boundaries. The live-map static catalog is exposed, but no authoritative cross-model state adapter exists, the external launcher attachment points at a different checkout, and in-game/browser validation is outstanding. Construction/development and site condition have only the limited NCR/Legion runtime slice described above.

# TEST RESULTS

## 2026-12-10 — reference kernel v0.1 (Python)
Command: `cd MOJAVE_FRONTLINES && python3 -m unittest discover -s tests`
Result: **9 passed, 0 failed** (0.02 s). Covers:
- T-A offensive → capture + event
- T-B commander death → succession, no resurrection
- T-C 10-day off-screen progression, deterministic under fixed seed
- T-H save/load round-trip, event seq idempotent

## Template for runtime tests
| Test | Build | Steps | Expected | Actual | Verdict |
|---|---|---|---|---|---|

## 2026-12-10 — reference kernel after logic fixes
`python3 -m unittest discover -s tests`: **14 passed**. 50 seeds x 180 days: ~93 conquests per campaign (before
the fixes also ~93).
In-game runtime tests: **none run.**

## 2026-12-10 — runtime probe, part 1 (in game, run by the user)
xNVSE 6.4.9 + JIP LN 57.30 under GE-Proton: Script Runner compiled `ln_mf_probe.txt` with no errors; new game wrote
`probe load count 1` to `mf_probe.log`. Part 2: after save, relaunch and load, the log shows `probe load count 2`, and the `.nvse` co-save holds the
variable. **Persistence across save/load works.** Not tested: loading an older save, main-loop callback.

## 2026-12-10 — timer probe (in game, run by the user)
`ln_mf_tick.txt` compiled and registered. Ticks logged at hour 152.009, then 176.017/.026/.034/.043 after a
longer wait: one tick per 6 game hours, four missed ticks caught up one per callback about 1 s apart.
**Not tested:** tick count across save/restart, cost per step with real work in it.

## 2026-12-10 — war slice and dashboard
17 tests pass. Original occupation lock (28 ticks / 7 days) in `sim/`: 50 seeds x 180 days went from ~93 to ~65 conquests.
Dashboard served the starting map and five emblems. `ln_mf_war.txt` and `ln_mf_ui.txt`: **not yet run in game.**

## 2026-12-12 — validated site-to-strategic-region crosswalk (Python only)
`python3 -m unittest discover -s tests -q`: **107 passed**. `python3 tools/gen_runtime.py --check`: **61 places, 212 files match**. The versioned JSON catalog covers all 61 named physical sites, gives each strategic region one named anchor, and flags 51 non-anchor assignments provisional. No ownership, simulation-state, or game snapshot behavior was changed; assignments still need review against authored strategic boundaries.

## 2026-12-12 — occupation delay and cost retuning (reference simulation)
`python3 -m unittest discover -s tests -q`: **102 passed**. 50 seeds × 180 days with a 14-day re-assault lock and an additional occupation cost of 20% of the committed force: median **45 conquests** (range 38–50), down from median 65 with the 7-day lock alone. Median final NCR and Legion holdings were each 3 of 10 regions. This is Python-only balance evidence; generated runtime scripts carry the 14-day lock, but the game runtime has not yet been tuned to reproduce the reference kernel's strength cost.

## 2026-12-10 — war slice, first run in game: FAILED to compile
`Max script expression length inside parenthesis (512 characters) exceeded` for both inline functions. Fixed by
compiling function files with `CompileScript` (`user_defined_functions/mf/`); `mf_load.log` records the result.
The fixed version has **not yet run**.

## 2026-12-10 — war slice running in game (user)
Both function files compiled (`mf_load.log`); the user saw the "is running" message from the war loop.
Not yet confirmed in game: captures, marker names, F10.

## 2026-12-10 — first war in game (user waited ~3 days)
12 war ticks, all caught up. Captures: Legion took Searchlight, NCR took Nipton and Red Rock Canyon; 7 attacks
repelled. Not yet confirmed by the user: pop-ups, marker names, F10.
User confirmed in game (2026-12-10): pop-ups, renamed map markers and the F10 report all work.

## 2026-12-10 — war expanded to 53 places (NOT yet run in game)
Unit tests pass; a Python copy of the tick rule gives about 5 captures in 3 days and 210-270 in 180 days,
with NCR usually ahead. Saves from the ten-place slice are upgraded (first ten slots unchanged).

## 2026-12-10 — HQs, faction caps, courier war phases (NOT yet run in game)
Python copy of the rule (open war, 10 seeds): after 180 days NCR ~18, Legion ~15, Khans ~5, Powder Gangers ~4,
Fiends ~1 places. Quest checks (`GetQuestCompleted`) and leader checks (`GetDeadCount`) are unverified in game.
Saves restart the war from the map (version 3). F11 forces a war phase for testing.

## 2026-12-10 — checkpoint prop preview, F7 (NOT yet run in game)
Places vanilla props in front of the player, one faction style per press; placed objects persist in the save
until F7 cycles past the last style. Positions are logged to mf_checkpoints.txt.

## 2026-12-10 — NCR chain of command (NOT yet run in game)
NCR attacks only by order: HQ -> colonel -> company officer -> unit moves -> battle, one operation at a time,
one war tick per step. A vacant or dead officer stalls the order 4 ticks and weakens it. Unit tests pass.

## 2026-12-10 — added officers (NOT yet run in game)
Plugin with 73 NPCs (Captain Jinx, 6 officers, 33 lieutenants, 33 sergeants); the war scripts place each once.
Unit tests read the plugin back. Not checked: that the game loads it and that the NPCs appear and behave.

## 2026-12-10 — second war version in game: FAILED to compile
`courier.txt` and `checkpoint.txt` failed to precompile, so the war (and officer placement) did not start. All
other function files compiled. Courier now names quests by editor id; probes added for the checkpoint commands.
Not yet re-run.

## 2026-12-10 — compile failure cause
`fSin` and `fCos` are JIP commands: variables with those names stopped `checkpoint.txt` compiling. `courier.txt`
failed on a declaration too (probably `rN`; not proven). Renamed; a test now rejects reserved names. Not re-run.

## 2026-12-10 — F7 checkpoint seen in game (user screenshot)
Legion preview renders: sandbag walls, barriers, fire barrel, banner, tent. Problems: a banner stands in the
road, and the tent floats where the ground drops. F7 now logs each prop's position to find out why.

## 2026-12-10 — added officers shot the player
User was killed by NCR soldiers. The copied base soldier had aggression 2 (attacks neutrals). All added NPCs
are now aggression 1 with no aggro radius. Not re-run; not proven that the shooters were the added ones.

## 2026-12-10 — officers seen in game (user)
Jinx and Cobbett found at the 188 Trading Post. They had spawned high in the air (one soldier died) and looked
like privates. Fixed: placed on the ground (heightmap or a nearby actor) and re-placed in existing saves;
uniforms by rank. Not re-run.

## 2026-12-10 — 188 Trading Post fortification (NOT yet seen in game)
22 props placed while the NCR holds it, set on the terrain heightmap; layout drawn on research/sites/188_Trading_Post.png.

## 2026-12-10 — F Company command post (NOT yet seen in game)
Tent with table, radio, cot, ammo and flag. Captain Jinx stands in it; Lt Cobbett and Sgt Dawson at the road
blocks. Added officers no longer carry AI packages. Saves rebuild the 188 fortifications.

## 2026-12-10 — F1 Platoon squads (NOT yet seen in game)
15 named soldiers (3 squads: corporal + 4 privates) placed with the 188 fortifications while the NCR holds it.
Same calm AI and trooper gear. Dead ones return only if the fortifications are rebuilt.

## 2026-12-10 — 188 Trading Post refitted against the real meshes (NOT yet seen in game)
User: first layout clipped everywhere. Cause: it used the terrain height, but the highway decks and road are
meshes above it, and the "flag" was a 400-unit hanging model. tools/render3d.py now renders the real models;
tools/forts.py stands each piece on the surface and moves it off anything it would clip. Whole interchange,
lanes through the road blocks kept clear, room around the vanilla traders.

## 2026-12-10 — idle routine (NOT yet seen in game)
Added NCR people now carry the vanilla sandbox package 129114 (stay within 256 units: idles, sitting, smoking).

## 2026-12-10 — return to post (NOT yet seen in game)
The idle routine resumes by itself after combat or talk (no conditions or schedule). On each war update, living,
non-fighting stationed people more than 5000 units from the player are moved back to their posts.

## 2026-12-10 — posts, ranks, patrols, The Fort (NOT yet seen in game)
Lieutenant Cobbett commands the 188 from a walled tent; Captain Jinx has a command post at El Dorado Substation.
Stair lookout instead of the tower with loose parts; fewer banners. Colonels run battalions, captains companies
(10 generic officers added). Two three-man patrols led by sergeants (JIP SetLinkedReference; check mf_load.log
for "patrol loaded"). Caesar's HQ is The Fort. The war restarts once (54 places).

## 2026-12-10 — seating fix (NOT yet seen in game)
User: a tent was sunk into the floor. tools/seating.py now measures every prop; forts.py refuses spots where the
ground rises or drops too far. Known: the El Dorado tent still overlaps the edge of a concrete pad (set aside).

## 2026-12-11 — commander AI ported to the game scripts (NOT yet seen in game)
46 tests pass, including 60-day runs of the generated scripts in tests/obscript.py (checks the rules, not whether
the game compiles them). Officers move to the new company sectors; war state restarts once (version 5).
To check in game: mf_load.log says "war loaded"; mf_ops.log fills with orders after a few game days.

## 2026-12-11 — stores and supply routes (NOT yet seen in game)
Manpower, supplies, morale and supply routes for the NCR and Legion; war state restarts once (version 6).
Checked by the headless runs in tests/ only. The commander AI build before it was never run in game either.

## 2026-12-11 — Legion detachment, long supply road, Nipton ruin (NOT yet seen in game)
59 tests pass in tests/ (headless). 136 script files now compile at load; neither compile nor performance has been
checked in game. To check: mf_load.log says "war loaded"; F10 shows both armies' stores; Nipton marked destroyed
when approached.

## 2026-12-11 — war-game campaigns, field works, colonel authority (NOT yet seen in game)
64 tests pass (headless). Campaign figures: research/factions/CAMPAIGNS.md. Installed; compile and play unchecked.

## 2026-12-11 — captains' works in the world (NOT yet seen in game)
66 tests pass; `tools/seating.py` reports 0 badly seated pieces against the game's meshes; five checkpoints and a
watch post checked by render only.

## 2026-12-11 — covert war and rebalance (NOT yet seen in game)
68 tests pass (headless). Figures in research/factions/CAMPAIGNS.md.

## 2026-12-11 — first launch of the commander war FAILED to compile
30 of 142 scripts were refused (act_*, scout_*, the Legion decide/pass). Causes fixed: a command passed as an
argument without parentheses (act), a semicolon inside message text (Legion), and suspected variable-name clashes
(scout; ln_mf_probe.txt records which). 70 headless tests pass. NOT yet confirmed in game.

## 2026-12-11 01:04 — commander war compiled and ran in game
mf_load.log: war, checkpoint, ui, patrol loaded; 155 function files precompiled. Only refusal: the probe for `fW`.
mf_ops.log reached tick 8 with orders, colonels' own calls, checkpoints, rangers, Legion raids. NOT checked: how
the checkpoints look in the world, performance.

## 2026-12-11 — Mod Configuration Menu page (NOT yet run in game)
MCM 1.5 + UIO 2.30 installed. Page "Mojave Frontlines": war phase, war report, war messages, raids/gangs/rangers.
71 headless tests pass; the translator cannot check MCM's commands. Check in game: mf_load.log says "menu loaded".

2026-12-11: user confirmed the menu page works in game.

## 2026-12-11 — company soldiers and officer hunters (NOT yet run in game)
Each company place: captain indoors (Mojave Outpost HQ, Forlorn Hope Command Center, HELIOS plant) or in a command
tent, every sergeant standing guard with three troopers, lieutenants walking a ring. Spots fitted to the meshes by
tools/garrison.py. No walking mesh found near Aerotech Office Park or Crimson Caravan Company: unchanged there.
Officer hunters: war rules only. 73 headless tests pass.
Added: four Legion decani at the Legion posts; hunters may kill only characters this mod added. NOT run in game.

## Construction balance check (2026-12-11, headless generated scripts, not the game)
20 seeds (not 50) x 180 days, building off vs on (BUILD_CHANCE 0 vs 12), means per campaign:

| | owner changes | NCR places at end | Legion places at end | total development | NCR supplies | Legion supplies |
|---|---|---|---|---|---|---|
| off | 44.8 | 19.4 | 7.0 | 110.0 | 6 | 295 |
| on | 41.0 | 19.5 | 7.0 | 121.1 | 4 | 283 |

Reading: building adds about 11 development levels across the map and does not shift who holds what. The NCR is
already near zero supplies in both runs, so it rarely builds; the Legion builds most. Conquests (~45 per 180 days)
are still above the ~65 target noted earlier being too high only if that target stands; unchanged by this work.
Not covered: 270-day runs, per-faction variance, 30 more seeds.

### NCR Logistics Corps (convoys lost cut deliveries 4% each, headless, 20 seeds x 180 days)
Owner changes 41.4, NCR places 18.2 (was 19.5 without the corps), Legion 7.1, development 120.8, NCR supplies 2.
The corps costs the NCR about one place on average; the south road matters more. Not seen in game.

### Tuned Logistics Corps (generated scripts, 50 seeds x 180 days; headless, not the game)
The first corps setting (burn 1/replace 1) destroyed nearly every convoy (mean peak 11.7 of 12 lost). Burn 0.5 barely
touched them (peak 1.9). Final: burn 1, replace 2/day, choke 0.5. Means: owner changes 41.8, NCR places 18.9
(min 17, max 22), Legion 7.0 (6-8), development 120.5, peak convoys lost 6.9 (2-12).
Findings NOT fixed: by day 180 the NCR is out of manpower and supplies in most seeds (mean 16.7 men, 2.5 supplies,
morale at the floor of 20), while the Legion keeps nearly 1,200 men and 290 supplies unspent. That predates the corps
(building off: NCR supplies 6). A 270-day, 30-seed run with the first corps setting showed the same shape (NCR supplies 0,
Legion morale falling to 51 mean). Territory stays stable, so the war is a stalemate of one exhausted and one idle army.

### Economy tuning (generated scripts, headless, not the game)
Changed: NCR deliveries 50 -> 58 a day, NCR replacements 10 -> 12 a day, Legion income 10 -> 14 a day (sim/command.py, shared
with the Python sim). Tried NCR 70/14 first: the NCR then took ~24 places and built heavily (rejected as dominating).
50 seeds x 180 days, before -> after: NCR places 18.9 -> 20.3 (16-25), Legion 7.0 -> 7.7 (7-10), NCR supplies 2.5 -> 15.7,
NCR morale 20.8 -> 28.6 (no longer pinned at the floor), Legion men left 1,192 -> 988 and supplies 292 -> 167 (it now spends).
30 seeds x 270 days: NCR 18.9 places (14-22), Legion 8.0 (7-11), owner changes 64, NCR supplies 2.6 and morale 21.7, Legion
supplies 47 and morale 35. Both armies are strained by day 270, which fits an overstretched NCR and a hard-pressed Legion, but the
NCR is again near the supply floor late on. Not run: the earlier 50-seed Python sim (sim/engine.py) after the income change beyond the unit tests.

### Five campaigns, minor factions as themselves (generated scripts, headless, 180 days each; not the game)
Who acts: Khans, Powder Gangers and Fiends field attackers (each took 1-22 places per campaign). New this change, no field army:
the Boomers shell NCR/Legion ground beside Nellis (8-36 hits), Black Mountain mutants raid HELIOS One (14-66 before tuning, 14-31 after
cutting to one place), the Followers mend condition of places next to their outpost. House, Brotherhood, Remnants and Bright only
defend (and cannot be wiped out); Utobitha could not be a full attacker because no leader record was found in the ESM.
Tuning after each campaign: seed 1 showed Black Mountain over-active -> one target place; seeds 2-3 showed the Legion taking only
2-3 places with 1,050 men idle -> wave ratio 2.5 -> 2.0 and wave size 150 -> 100 (Legion then took 3-5 and spent its supplies);
seeds 4-5 needed no change. 50 seeds after: NCR 19.2 places (14-24), Legion 8.7 (7-11), owner changes 38, NCR morale 26.6,
Legion men left 818 and morale 49.8. The NCR still hits zero supplies in some seeds.

### The Strip and Freeside added (generated scripts, headless; not the game)
7 places appended after the original 54 (indices 54-60): Lucky 38 (House), Gomorrah (Omertas), The Tops (Chairmen), Ultra-Luxe
(White Glove), Atomic Wrangler (independent), Silver Rush (Van Graffs), King's School of Impersonation (Kings). Five factions
added (indices 14-18). Markers are the casinos' outside doors from FalloutNV.esm; they sit in TheStripWorldNew / FreesideWorld.
Old saves: the new places are initialised once from the map; the original 54 keep their state (tested).
50 seeds x 180 days after: NCR 18.7 places (14-24), Legion 9.0 (6-11), owner changes 44, NCR morale 24, Legion morale 54.
The families hold their casinos in every campaign and cannot be wiped out; they do not attack or fight yet.
Not done: soldiers or officers at the casinos (no layouts; they are in other worldspaces, so the pool and spawner are
untried there), per-family behaviour, the casino quest states, the pool's distance check in those worldspaces.

### Families and the Kings act (generated scripts, headless; not the game)
New per-tick rules (`families`): Omertas skim NCR convoys (-3 supplies, only in phases with raids), Van Graffs sell arms to the NCR
(+2), Chairmen security reinforces the Strip's garrison, White Glove patronage mends the casinos, the Kings mend and patrol Freeside.
Fiends and Powder Gangers now also prey on the Strip and Freeside's edges, which the Chairmen and Kings answer. One 180-day
campaign (seed 2): gangs prey on those edges 47 times, Omertas skim 63 times, Van Graffs deliver 57, Kings patrol 22, Chairmen 4;
no family garrison ends above its base. 50 seeds x 180 days: NCR 18.7 places, Legion 8.9, owner changes 43.8, NCR supplies 12, no
meaningful shift from before. Skim and contract roughly cancel (about -75 NCR supplies a campaign net in seed 2).
Still not done: soldiers at the casinos and Freeside (the mesh tools only read the main wasteland worldspace), quest states,
and the numbers are unseen in game.

### Casino and Freeside guards (generated, fitted to meshes; not the game)
`tools/render3d.py`, `tools/garrison.py` now read any worldspace; `tools/casinos.py` fitted 17 mod-added guards (3 each at
Gomorrah, The Tops, Ultra-Luxe, Silver Rush, King's School; 2 at the Atomic Wrangler) in front of each outside door, facing outward,
in TheStripWorldNew and FreesideWorld. Plugin records 0xC20-0xC24 (Omerta, Chairman, White Glove, Van Graff, Kings guards) are copies of
two self-contained vanilla bases (Casino Guard 14EFEF, Kings Gang Member 118392) with their faction replaced by the family's and a
standing routine. They are pooled like the garrisons; the pool looks at a worldspace only while the player is in it.
Lucky 38 has no guards: no usable securitron base was found. Door facing uses a "side with walkable ground" guess.
Unverified: spawning and distance checks in those worldspaces, that the guards look right, 50-seed balance not rerun (no war change).

### Intel system for the NCR and Legion (generated scripts, headless; not the game)
Commanders price targets and threats from scouted garrisons (NCR 35%, Legion 60% per tick for hostile places beside their ground,
assumed 20 where never seen) instead of the true numbers. 20 seeds x 180 days: NCR 19.2 places (14-24), Legion 8.7 (7-11),
Khans 4.9, NCR supplies 4.2, NCR morale 22. The same 20 seeds with perfect scouting (100%): NCR 18.9, Legion 8.8, NCR supplies 24.0,
morale 26.2. So fog costs the NCR supplies (it reinforces and attacks on bad numbers) without changing the map. NCR supplies near
the floor are the thing to watch. Tests: tests/test_runtime.py TestIntel. One older test (families, seed 2) needed 120 days
because the extra random draws changed its sequence. Not run in the game.

### Officers' own minds (generated scripts, headless; not the game)
Freelance attacks, lapsing orders, loyalty, Oliver buying goodwill, Legion favour and rivalry. Two bugs found by the tests and
fixed: the freelance check overwrote the real order (the Legion then barely attacked and was crushed to 3 places), and freelance
attacks ignored the no-supplies rule. 30 seeds x 180 days after: NCR 18.7 places (14-25), Legion 8.4 (2-11), Khans 5.4, NCR
supplies 16.5, morale 27.3, Legion men left 974. In 8 campaigns: Gatlin and Everett attacked on their own 14-15 times each, Moore
and Hsu twice, Everett let 8 orders lapse; Oliver bought goodwill about 40 times a campaign. In seeds where the NCR is starved all
four colonels sit at loyalty 1. The Legion's rivalry fired twice in 8 campaigns (two regions only). Not run in the game.

### Five campaigns, officers' minds, two tuning rounds (generated scripts, headless; seeds 101-105, then 201-205)
Round 1 (seeds 101-105) showed all four NCR colonels at loyalty 1 by the end (resentment -2 a tick while stores were under the attack
minimum, Oliver's goodwill too slow), Hsu freelancing 1-3 times despite duty 90, and the Legion's rivalry never firing (favour faded
a point every tick). Changes: resentment -1 only when stores are under 5; Oliver pays every day and gives +15; favour fades in a quarter
of ticks; the freelance chance now includes duty. Round 2 (seeds 201-205): loyalty ends at its base (Moore ~54, Hsu ~21-25, Everett
~31-40, Gatlin ~44), Hsu never freelanced, Everett 2-3 and Gatlin 1-2 times, the Legion branches took men from each other 1-3 times
in three campaigns, NCR 18-24 places, Legion 7-9. 30 seeds x 180 days: NCR 18.8 places (15-22), Legion 8.1 (4-11), Khans 5.7, NCR
supplies 17.8, morale 27.8, Legion men left 946. The NCR is still starved and at the morale floor in about half the campaigns; the Legion
sometimes sits at morale 20 with 900-1,200 men it cannot use. Not run in the game. A test that depended on seed 2's luck now forces its case.

## 2026-12-12 — live-map static catalog foundation (Python-tested; in-game unverified)
`tools/map_server.py` exposes a stable-hash `/catalog` of all 61 physical sites, the 10 strategic regions, factions/colors, faction-scoped captain sectors, NCR colonel labels, and explicit anchor/provisional crosswalk status. `/state` retains its legacy site-indexed `{alive,tick,holders}` shape; the UI labels these values as a game debug snapshot and catalog command/region fields as reference metadata. GET-only behavior is tested; malformed partial state records are ignored. `tools/map_server.py` defaults to 8766 to avoid the dashboard's 8765 default, with `MF_MAP_PORT`/CLI override. The supplied external launcher points at another checkout, so direct invocation is `python3 tools/map_server.py [game-folder] [port]`. Focused Python tests pass; the full suite reports **110 passed**. Embedded JS syntax and the non-mutating generated-runtime parity check pass. Not tested in-game or in a browser against a live save.

## 2026-12-12 — shared physical-site map adapter (Python tests + generated runtime parity)
`sim/geography.py` is now the shared source for the 54 original authored sites plus seven appended Strip/Freeside sites (61 total). `sim/command.py` and `tools/gen_runtime.py` consume it; original persisted indices 0-53 remain unchanged. NCR command regions now cover all seven appended sites. Tests verify both models have identical sites and neighbourhoods, all adjacency links are reciprocal, and original site order is preserved. `python3 -m unittest discover -s tests -q`: **103 passed**. `python3 tools/gen_runtime.py --check`: **61 places, 212 files**, all generated runtime files match the generator. The generator was run to refresh touched files from the updated adjacency, including Strip neighbourhood references. A later audit replaced the old write-on-`--check` behavior with a non-mutating verifier. **Not compiled or run in game**; no strategic-region crosswalk or single shared engine/command/runtime state exists yet.

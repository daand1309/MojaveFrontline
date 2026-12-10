# lore.md — Fallout: New Vegas faction map + how the decompilation works

Written 2026-12-10 from two sources: the `momusdigital/fnv_decomp` tree (byte-exact decompilation of
`FalloutNV.exe` 1.4.0.525) and The Fallout Wiki (fallout.wiki). Every engine claim below is anchored to a
class, address or function in the decomp; every lore/placement claim is from the wiki and marked as such.

**Read this first, it matters for the mod:** the executable does not contain the Mojave's map data. Who owns
which cell is baked into `FalloutNV.esm` (XOWN records, ECZN encounter zones, FACT ranks, placed NPCs). The
decompilation tells you *how the engine resolves* control, hostility and reputation; the ESM tells you *what the
values are*. Part IX lists what still has to be read out of the ESM in FNVEdit/GECK.

---

# PART I — THE DECOMPILATION TREE

## I.1 What it is

| Fact | Value |
|---|---|
| Target | Fallout: New Vegas PC **1.4.0.525** (Steam app 22380, base or Ultimate) |
| Units (translation units) | 2,989 |
| Functions | 68,657 (+ 1,954 EH tails = **70,611** "in scope") |
| Bytes | 11,458,056 (+ 138,526 EH tail bytes) |
| Files | 4,117 in `src/` (2,988 `.cpp`), 2,319 headers in `include/` |
| Licence | CC0 1.0 for the contributors' own work; no game code, data, or binaries |
| Proof | Every listed function compiles to the original bytes at the original address, relocations resolved |

## I.2 Layout

| Path | Holds |
|---|---|
| `src/` | The code, one file per original `.obj`, subfolders by provenance |
| `include/` | Shared class/enum headers, one class per file (`Actor.h`, `TESFaction.h`, …) |
| `build/units.json` | 26 MB build recipe: source, compiler, flags, `functions[]`, `symbols{}`, `eh_tails` |
| `build/image_check.json` | SHA-256 probes that fingerprint the user's own executable |
| `tools/` | `msvc.py`, `compare.py`, `build_and_match.py`, `compare_builds.py`, `unwind_names.json`, `verified_eh.json` |
| `third_party/zlib-1.2.1/` | Vendored zlib, `inflate.c` patched as the game patched it (`patches/`) |

`src/` by origin and weight (units / functions):

| Folder | Units | Functions | What it is |
|---|---:|---:|---|
| `generated/` | 14 | 21,936 | Static initializers, CRT callbacks, setting/global-object init arrays |
| `staging/` | 277 | 13,302 | Address-block dumps (`blk_00ac0000_od.cpp`) not yet split by class |
| `fallout_shared/` | 543 | 11,429 | Game code shared with the engine's base classes |
| `fallout/` | 354 | 8,014 | Game code proper: AI, interface, magic, save/load |
| `havok/` | 902 | 5,921 | Havok 7.1.0 physics |
| `gamebryo2.2/` | 520 | 4,613 | Gamebryo 2.6 engine (Ni* classes) |
| `bsshader/`, `speedtree/`, `bsmenu/`, `bscore/`, `bsaudio/`, `bssystem/` | ~230 | ~2,300 | Bethesda subsystems |
| `unmapped/` | 65 | 332 | Matched functions with no known owning class |

## I.3 The build recipe

```
unit  = { source, compiler: sp1|rtm|vc8, flags[], functions[{address, symbol, size}], symbols{}, eh_tails[], literal_symbols[] }
```

- `sp1` = VC++ 2008 SP1 (2,714 units), `rtm` = VC++ 2008 original release (274), `vc8` = VC++ 2005 SP1 (1).
- 44 distinct flag sets. The game was built inconsistently: 1,274 units `/O2`, 852 `/Od /Oy-`, 212 `/Od /Oy- /GF`,
  159 `/O2 /GS- /EHs-c-`, plus `_ob1_` / `_o2_` / `_od_` `*_variant.cpp` twins for the same source built differently.
- `symbols{}` binds a decorated name to an original address: this is how a call to a global or a vtable entry
  resolves to the same bytes as a hard-coded number.
- `eh_tails` are the unwind funclets and `__ehhandler$` stubs the compiler emits into `.text$x`; the linker places
  them away from the function, so they are located through the handler pointer each function pushes.

## I.4 How a match is proven

1. `tools/msvc.py` runs `cl.exe` (under Wine off Windows) with the unit's exact flags.
2. `tools/compare.py` parses the i386 COFF object, applies every relocation through `symbols{}`, and compares the
   bytes with the PE at the original address; trailing padding ignored; EH tails compared separately.
3. `tools/build_and_match.py --image <your FalloutNV.exe>` does this for the whole tree. It refuses any image that
   fails `build/image_check.json` and never prints executable bytes.
4. `tools/compare_builds.py plan|shard|report` is the CI check: it builds the affected units at `main` and at the
   change and compares them, so it needs no copy of the game.

## I.5 Annotation vocabulary (what the comments mean)

```cpp
// @fnv 0x0066dda0                          <- the address this body reproduces (70,219 of these)
// src: XBOX_PDB 0x0066dde0                 <- provenance of the NAME, not the code (34,562)
// pdb: ActionPoints::GetActionPoints | ActionPoints.obj | debug, high   <- original symbol, obj, build, confidence
// pdb params: aeAction, abVATS   // pdb locals: fresult                <- original parameter/local names
```

`// src:` tag frequency: `XBOX_RETAIL_PDB` 9,407 · `XBOX_PDB` 8,141 · `COMMUNITY` 7,181 · `GUESS` 5,675 ·
`HAVOK_LIB` 1,782 · `EXE` 1,007 · `XBOX_DEBUG_PDB` 829 · `HAVOK_SRC` 291 · `GAMEBRYO_LIB` 217.
`GUESS` names carry `confidence: low` (4,260), `medium` (1,062) or `high` (352).

Still unfriendly in places: ~142k references to `FUN_00xxxxxx` / `DAT_00xxxxxx`, fields named `unk0B8`, and
bodies that cast raw offsets (`((TESScriptableForm*)((char*)this + 0x88))->InitItem(...)`).

## I.6 Recipes for finding things

```bash
grep -rn '@fnv 0x0066dda0' src/            # address -> source
grep -rn 'src: XBOX_PDB' src include       # every name from one source, to review or roll back
grep -rn 'GUESS .*confidence: low' src     # weakest names
python3 - <<'EOF'                          # address -> unit + decorated symbol + flags
import json; d=json.load(open('build/units.json'))
for u in d['units']:
    for f in u['functions']:
        if f['address']=='0x00402ea0': print(u['source'], u['compiler'], u['flags'], f['symbol'])
EOF
```

## I.7 Rules that constrain any change

- Renames, comments, reformatting, header restructuring and moving functions between units are allowed; **anything
  that changes emitted bytes is not**.
- Renaming a function means putting its new decorated name at the same address in *every* unit that lists it.
- Adding a declaration or a string can renumber `$SG` literal labels; the check flags that.
- Only `src/`, `include/`, `build/units.json` and `*.md` may change in a PR; tools, `.github/` and `LICENSE` are
  owner-only.
- Never commit any part of the game.

---

# PART II — HOW THE ENGINE MODELS "WHO CONTROLS WHAT"

There is **no global territory object** in the engine. "Control" in vanilla FNV is the sum of six independent
data layers. A faction-war mod has to drive these, and expect nothing else to exist.

### Layer 1 — `TESFaction` (FACT record), size 0x4c

```cpp
class TESFaction : public TESForm, public TESFullName, public TESReactionForm {
    FactionSaveData   data;              // iFlags; bit 16 = player is an enemy of this faction
    TESReputation*    pReputation;       // +0x38  link to the REPU record, if any
    BSSimpleList<FactionRankPresentation*>* m_rankDataList;  // +0x3c
    int               iMajorCrime;       // +0x44  bounty for a major crime against this faction
    int               iMinorCrime;       // +0x48  bounty for a minor crime
};
```

Membership is not a list on the faction: it is a pointer on each actor (see Layer 4). `TESFaction` carries the
faction's *policy*: reaction list, crime values, reputation link, rank names.

### Layer 2 — Cell ownership (`ExtraOwnership`, XOWN)

```cpp
class ExtraOwnership : public BSExtraData { void* pOwner; };
```

`TESObjectCELL::GetOwner()`, `IsActorCellOwner(actor)` and `TESObjectCELL_GetOwnershipRank()` resolve it. This is
what decides whether taking an item is theft and which faction's crime faction is notified. It does **not** spawn
anyone.

### Layer 3 — Encounter zones (ECZN) — the real "territory"

```cpp
class EncounterZoneData { TESForm* m_pOwnerForm; char m_cRank; ... };
class BGSEncounterZone : public TESForm { EncounterZoneData Data; CellDetachData GameData; };
```

`m_pOwnerForm` is the faction that owns the zone. When a cell with an encounter zone is visited, the level-list
spawns resolve inside that faction (`BGSEncounterZone::GetCalculatedLevel`, `DetermineLevel`, `ShouldCellRecalc`,
`QNeverReset`). This is what makes the Mojave feel "NCR country" or "Legion country": the patrols you meet are
that zone owner's spawns. Changing control by territory means changing ECZN owners — a data change, not a script
one: there is no Papyrus/NVSE call in vanilla for it.

### Layer 4 — Actor faction membership and rank

Actors carry a list of `{faction, rank}` (on the base form; runtime overrides live in `ExtraFactionChanges`, which
exposes `AddToFaction`, `SetFactionRank`, `RemoveFaction`). Rank gates dialogue, services and gear. Scripts use
`SetFactionRank` / `GetFactionRank` (both present in the exe as `Cmd_SetFactionRank_Execute`,
`Cmd_GetFactionRank_Execute`).

### Layer 5 — The reaction matrix (XNAM inside FACT)

```cpp
class TESReactionForm : public BaseFormComponent {
    BSSimpleList<ReactionInfo*> m_kReactionList;   // faction -> {fight reaction, values}
};
// TESFaction::GetFactionReaction(other) -> TESReactionForm::GetReaction(other)
// TESReactionForm::GetFactionCombatRelation(), SetFightReaction()
enum _FightReaction { NEUTRAL=0, ENEMY=1, ALLY=2, FRIEND=3 };
```

This is the enemy/ally graph: NCR vs Legion ENEMY, NCR vs Powder Gangers ENEMY, Khans vs NCR ENEMY, and so on.
It is what the AI consults before shooting. `TESFaction::GetPCAnEnemy()` is just `data.iFlags & 16` — the "player
is hostile" bit, not a computed relation.

### Layer 6 — Reputation (REPU)

```cpp
class TESReputation : public TESForm, TESFullName, TESIcon, BGSMessageIcon {
    ReputationLimitData data;   // m_fMaximumReputation
    float fPositiveValue;       // +0x44  Fame
    float fNegativeValue;       // +0x48  Infamy
    ReputationType rSound;      // +0x4c
};
```

Reputation is **data-driven**: any number of REPU records can exist, and a faction links to one by pointer
(`pReputation`). The rank cut-offs are not hard-coded either — `GetReputationRank` reads three `Setting` globals
(`DAT_011cba7c`, `DAT_011cbc70`, `DAT_011cbd68`), i.e. GMSTs, which is why each faction has its own thresholds.

Script surface present in the exe: `AddReputation`, `AddReputationExact`, `GetReputation`, `GetReputationPct`,
`GetReputationThreshold`, `SetFactionRank`, `GetFactionRank`.

---

# PART III — FACTIONS AS DATA (form IDs)

`FalloutNV.esm` contains **682 FACT records** (from the wiki's technical table). Most are FO3 leftovers, sub-factions
or per-location combat factions. These are the ones that matter; load order aside, these are vanilla IDs.

## III.1 The combat-relevant core

| Faction | Editor ID | Form ID |
|---|---|---|
| New California Republic | `NCRFactionNV` | `000A46E7` |
| NCR (obsolete twin, do not use) | `NCRObsolete` | `000A23C0` |
| Caesar's Legion | `VCaesarsLegionFaction` | `000EE68A` |
| Legion (Cottonwood Cove) | `VCaesarsLegionCCoveFaction` | `00137324` |
| Legion (The Fort) | `vCaesarsLegionTheFortFaction` | `00154418` |
| Legion (Nelson) | `CaesarsLegionNelsonFaction` | `0012677F` |
| Legion (Techatticup) | `CaesarsLegionTechMineFaction` | `001400F9` |
| Legion (Hoover Dam assault) | `VHooverDamCaesarsLegionFaction` | `0014DA53` |
| NCR (Nelson) | `vNCRNelsonFaction` | `0014F1A8` |
| NCR (Forlorn Hope) | `VNCRForlornHopeFaction` | `001295A4` |
| NCR (HELIOS One) | `VNCRHeliosFaction` | `000E5065` |
| NCR (McCarran patrols) | `VNCRMcCarranPatrollerFaction` | `000FEA06` |
| NCR (street patrols) | `VNCRStreetFaction` | `0011A9F2` |
| NCR (MPs) | `VNCRStreetMPFaction` | `00129442` |
| Powder Gangers | `PowderGangerFactionNV` | `00101F42` |
| Powder Gangers (NCR CF) | `NCRCFPowderGangerFaction` | `0008D395` |
| Powder Gangers (Eddie's crew) | `NCRCFEddieGangerFaction` | `000EB675` |
| Powder Gangers (Vault 19) | `Vault19PowderGangerFaction` | `00173507` |
| Powder Gangers (Goodsprings) | `GoodspringsPowderGangFaction` | `00104C7E` |
| Great Khans | `GreatKhansFactionNV` | `000E78C5` |
| Great Khans (Papa Khan's guard) | `PapaKhanFaction` | `0017AF2C` |
| Great Khans (Boulder City) | `BoulderCityGreatKhanFaction` | `00110FE9` |
| Fiends | `FiendsFactionNV` | `000EF323` |
| Boomers | `BoomerFaction` | `000FED3F` |
| Brotherhood of Steel | `BrotherhoodSteelFaction` | `0001D3FE` |
| Brotherhood (FNV variant) | `VBrotherhoodOfSteelFaction` | `00154307` |
| Brotherhood (Hidden Valley ranks) | `HVBrotherhoodKnightFaction` / `...PaladinFaction`(sic) | `000E5438` / `000E5439` |
| Followers of the Apocalypse | `FollowersOfTheApocalypseFaction` | `00117E12` |
| Kings | `KingsFaction` | `00111484` |
| Chairmen (The Tops) | `VTopsChairmenFaction` | `00117508` |
| Omertas (Gomorrah) | `OmertaFaction` | `0010C6F8` |
| White Glove Society | `VWhiteGloveSocietyFaction` | `00116F10` |
| Mr. House / Lucky 38 | `Lucky38MrHouseFaction` | `00175C2F` |
| Yes Man | `VYesManFaction` | `0016A21B` |
| Van Graffs | `VanGraffFaction` | `00118368` |
| Crimson Caravan | `CrimsonCaravanFactionNV` | `000FED1D` |
| Gun Runners | `GunRunnerFactionNV` | `000E6050` |
| Westside | `WestsideFactionNV` | `000F9DD6` |
| Westside thugs | `WestsideThugFactionNV` | `000FC9F4` |
| Scorpions (Westside gang) | `ScorpionsGangFactionNV` | `000F7A4E` |
| Vipers | `VWastelandNVBanditViperFaction` | `0015F16E` |
| Jackals | `VJackalsGangFaction` | `00168992` |
| Greasers (North Sewers) | `FreesideThugFaction`-adjacent? see note | — |
| Enclave Remnants | `RemnantsFaction` | `001680A8` |
| Bright Brotherhood | `REPCONBrightBrotherhoodFaction` | `0008058D` |
| Black Mountain Nightkin (Utobitha) | `BlackMountainNightkinFaction` | `000E9481` |
| Nightkin (generic) | `NightkinFaction` | `000E6758` |
| Jacobstown | `JacobstownFaction` | `0013DE87` |
| Freeside locals | `FreesideLocalFaction` | `0011640A` |
| Freeside NCR squatters | `FreesideNCRFaction` | `00129373` |
| Goodsprings | `GoodspringsFaction` | `00104C6E` |
| Primm residents | `PrimmResidentsFaction` | `000D7F56` |
| Novac settlers | `NovacGenericTownie` | `000BB9E8` |
| Boulder City NCR | `BoulderCityNCRFaction` | `0011C2C8` |
| Freeside gate safe zone | `DontTazeMeBroFaction` | `001736FF` |
| NCR hit squad (reputation hitmen) | `VEFR02NCRHitSquadFactionNV` | `0015FE9E` |
| Legion sniffer (reputation hitmen) | `VCaesarsLegionSnifferFaction` | `001252C7` |
| Khan sniffer | `VKhanSnifferFaction` | `00141AA2` |
| Powder Ganger sniffer | `VPowderGangerSnifferFaction` | `00141AA3` |
| Crucified NCR troopers (Nipton) | `CrucifiedNCRFaction` | `0014EA1E` |

Armor-specific twins exist and are what make faction armour work: `ArmorNCRFactionNV` `00134B6C` /
`ArmorNCRFactionNVEnemy` `00134B47`, and the same pair for Legion (`00134B6E`/`00134B49`), Khans
(`00134B6B`/`00134B48`), Powder Gangers (`00134B6D`/`00134B4B`), Brotherhood (`00134B6A`/`00134B4A`) and White
Glove (`00163115`).

Note: the Greasers don't have a dedicated faction record in the technical list; they are Freeside thugs. Verify in
FNVEdit before relying on it.

---

# PART IV — REPUTATION

## IV.1 Mechanics

- Two independent pools per REPU: **Fame** (`fPositiveValue`) and **Infamy** (`fNegativeValue`).
- Each pool is split into 4 ranges by 3 GMST thresholds; the 4×4 combination yields the 16 named ranks:
  Neutral, Accepted, Liked, Idolized / Shunned, Mixed, Smiling Troublemaker, Good-Natured Rascal / Hated,
  Sneering Punk, Unpredictable, Dark Hero / Vilified, Merciful Thug, Soft-Hearted Devil, Wild Child.
- Script bump sizes: editor integer 1/2/3/4/5 → reputation change 1/2/4/7/12.
- Reputation is **per faction *and* per settlement** — 8 faction meters and 5 town meters.
- It is never subtractive: infamy can only be offset, never removed, except the scripted NCR resets (Crocker after
  visiting House), the Legion reset (after confronting Benny at the Tops) and Garret's paid rumours in Freeside.

## IV.2 Thresholds (minimum points per range)

| Reputation | Range 1 | Range 2 | Range 3 | Range 4 |
|---|---:|---:|---:|---:|
| Boomers | 0 | 8 | 25 | 50 |
| Brotherhood of Steel | 0 | 3 | 10 | 20 |
| Caesar's Legion | 0 | 15 | 50 | 100 |
| Followers of the Apocalypse | 0 | 8 | 25 | 50 |
| Great Khans | 0 | 5 | 15 | 30 |
| Powder Gangers | 0 | 5 | 15 | 50 |
| New California Republic | 0 | 12 | 40 | 80 |
| White Glove Society | 0 | 2 | 5 | 10 |
| *Settlements* | | | | |
| Freeside | 0 | 11 | 35 | 70 |
| Goodsprings | 0 | 3 | 8 | 15 |
| Novac | 0 | 3 | 10 | 20 |
| Primm | 0 | 5 | 15 | 30 |
| The Strip | 0 | 6 | 20 | 40 |

Legion's scale is the steepest (100 to Idolized) and the Khans' the shallowest of the majors (30): the design
intent is that Legion loyalty is earned by many actions, Khan loyalty by a handful.

Note the 5 settlement meters exist as REPU records tied to settlement "factions" (Goodsprings, Primm, Novac,
Freeside, The Strip). A mod that adds a region should follow the same pattern, not invent a parallel system.

---

# PART V — THE MOJAVE AT GAME START

"Start" = the state after Doc Mitchell's house, before the player has done anything. Where a place changes as soon
as it is approached (Nipton, Searchlight), that is flagged.

## V.1 New California Republic

**HQ in-theatre:** Camp McCarran (Col. James Hsu). **Political HQ:** the NCR Embassy on the Strip (Amb. Dennis
Crocker). **Ranger HQ:** Camp Golf (Chief Hanlon). **Field command:** Hoover Dam (Gen. Lee Oliver, Col. Cassandra
Moore).

NCR holds the southern and eastern corridor: Mojave Outpost (Ranger Jackson), the I-15, Primm's outskirts
(Lt. Hayes' squad is camped outside town, not in it), Nipton Road, Searchlight (until the Legion attack), NCR
Correctional Facility's exterior perimeter, Boulder City, HELIOS One (Lt. Haggerty), Aerotech Office Park, the
Sharecropper Farms, Camp McCarran, the 188 Trading Post, Camp Golf, Bitter Springs (refugee camp, Capt. Gilles),
Camp Forlorn Hope (Maj. Polatli), Hoover Dam, and the Ranger stations (Alpha, Charlie, Delta, Echo, Foxtrot).

**Loses at start / pending:** Nipton (already destroyed by Vulpes before the Courier arrives), Nelson (taken by
Dead Sea; survivors in Forlorn Hope), Camp Searchlight (Legion radiological attack triggers on approach),
Ranger Station Charlie and Foxtrot (wiped, found dead), Camp Guardian (wiped by lakelurks, not Legion), NCR CF
(lost in the convict breakout that precedes the game).

**What it actually controls mechanically:** McCarran, the Dam, Golf, Forlorn Hope, HELIOS and the Strip embassy are
the NCR's encounter-zone-owned territory; the rest of the corridor is placed-NCR patrols plus quest state.

## V.2 Caesar's Legion

**HQ in-theatre:** The Fort / Fortification Hill (Caesar, Legate Lanius). **Forward base:** Cottonwood Cove
(Aurelius of Phoenix; the ferry across the Colorado). **Reinforcement base:** Legate's Camp, east of the Dam.

Legion holds, on the map: The Fort, Cottonwood Cove, Nelson (Dead Sea), Nipton (ruins, Vulpes), Techatticup Mine
(Alexus, NCR prisoners), the Legion Raid Camp, and the east bank of the Colorado generally. Its rear — Arizona
Spillway, Dry Wells, Malpais, Phoenix, Two-Sun, Flagstaff, Grand Canyon — is off-map or DLC-adjacent.

**Start-state mechanics:** the Legion is deliberately *under-represented* on the map compared to the NCR. It fights
through proxies (Khans at Red Rock, Omertas at Gomorrah, White Glove's Mortimer plot, Van Graffs' weapons) and
through raids. That asymmetry is the single most important thing to preserve or deliberately break in a faction-war
mod: the Legion's army is in Arizona, and only a raid force is in Nevada until the Dam.

**Real Legion occupancy is location-faction-level:** `VCaesarsLegionFaction` is the diplomatic root; the troops at
Nelson, Techatticup, the Fort and the Cove use their own sub-factions (see Part III), which is how the game keeps
them hostile to NCR without making every Legion NPC globally coordinated.

## V.3 Mr. House / the Strip

Lucky 38 (House, securitrons), the Strip proper (NCR Embassy, Vault 21, the three casinos), and the treaty that
keeps the NCR out of the casinos. House controls the Dam's power grid and the securitron army (in storage until
the Platinum Chip). His territory is one building plus a robot army, not a region: this is why a territory mod must
give him a non-geographic control mechanism.

## V.4 Yes Man / Independent

Starts as an inert securitron in Benny's room at the Tops. Independent Vegas is not a faction presence at start; it
is a quest tree (`VYesManFaction` `0016A21B`).

## V.5 The Three Families (the Strip)

| Family | Casino | Leader at start | Notes |
|---|---|---|---|
| Chairmen | The Tops | Benny (Swank as alternate) | House's tribe; Benny is already plotting |
| Omertas | Gomorrah | Nero / Big Sal | Already dealing with the Legion through Cachino |
| White Glove Society | Ultra-Luxe | Marjorie | Mortimer is running the cannibal plot, Legion-adjacent |

Each runs only its own casino; the Strip's streets are House's securitrons and the NCR embassy's MPs. Their
combat factions (`VTopsChairmenFaction`, `OmertaFaction`, `VWhiteGloveSocietyFaction`) are small and mostly
interior.

## V.6 Brotherhood of Steel — Hidden Valley

Elder McNamara, holed up in the Hidden Valley bunker behind a sealed door, hostile to the NCR since HELIOS One
(Operation Sunburst, 2276). Patrols the area around the bunker only. Also holds an Abandoned BoS Bunker and a
Safehouse. At start they are a *siege* faction: no territory beyond the bunker, but they shoot NCR on sight.

## V.7 Great Khans — Red Rock Canyon

Papa Khan, Red Rock Canyon, the Red Rock Drug Lab, a Great Khan Encampment, and Boulder City (hostage standoff with
the NCR). Nominally allied with the Legion (Karl the emissary is in camp at start); actually fighting the NCR over
the Bitter Springs massacre. Weakest major-adjacent faction by reputation thresholds (30), reflecting how few deeds
reach them.

## V.8 Fiends — Vault 3 and South Vegas Ruins

Motor-Runner (Vault 3), Cook-Cook, Violet, Driver Nephi (South Vegas Ruins and their camps), plus Zapp's Neon Signs
and Violet's trailer compound. Hostile to everyone; the NCR's actual day-to-day war is with them, not the Legion.
They are the reason McCarran is a fortress and the Sharecropper Farms have a body count.

## V.9 Powder Gangers — NCR CF, Primm, Vault 19

Eddie (NCR CF), Samuel Cooke (Vault 19, plotting against the NCR independently of Eddie), Joe Cobb (Goodsprings
shakedown at start). Camps north/east/south/west of the CF, Jean Sky Diving, Hunter's Farm, Whittaker Farmstead,
the Bison Steve in Primm. The CF breakout precedes the game, so the prison is theirs from minute one.

## V.10 Boomers — Nellis Air Force Base

Pearl, isolated behind artillery and the airstrip. Hostile to outsiders until convinced otherwise; no territory
outside Nellis. The single best example of a faction whose "control" is entirely a no-go zone.

## V.11 Followers of the Apocalypse — Old Mormon Fort

Julie Farkas, the Fort in Freeside, the New Vegas Medical Clinic, a Safehouse and an outpost. Not a military
presence: they hold ground by being useful. Reputation meter exists (0/8/25/50).

## V.12 Kings — Freeside

The King, the School of Impersonation, and Freeside's streets by influence rather than by force. In friction with
the NCR squatters (`FreesideNCRFaction`) and with the Van Graffs.

## V.13 The trade and industry bloc

| Faction | Base | Start-state posture |
|---|---|---|
| Gun Runners | Compound beside Freeside's east gate | NCR-aligned manufacturer; sold to both sides in practice |
| Crimson Caravan | HQ between Freeside and the Strip | NCR-aligned; Alice McLafferty is sabotaging rivals |
| Van Graffs | Silver Rush, Strip | Independent arms dealers, in bed with the Legion |
| Mojave Express | Primm (Nash Residence) | Neutral courier network; the player's employer |
| Westside Cooperative / Militia | Westside, the Thorn | Independent, NCR-sympathetic, threatened by the Scorpions |

## V.14 The local and minor groups

| Faction | Where | Posture at start |
|---|---|---|
| State of Utobitha | Black Mountain, Black Rock Cave | Tabitha's Nightkin; hostile, broadcasts, not aligned |
| Bright Brotherhood | REPCONN Test Site | Ghouls, wants to leave; not hostile unless provoked |
| Davison's Nightkin | REPCONN Test Site | Separate Nightkin cell, unstable |
| Jacobstown | Jacobstown, Mount Charleston | Marcus's super mutants; neutral, isolationist |
| Enclave Remnants | Remnants Bunker | Dormant; recruited by Arcade late |
| Vipers | Highway 95 Viper's Encampment, Searchlight East Gold Mine | Raiders; hostile |
| Jackals | Jackal Shack, Bradley's Shack, NHP Station, Nipton Road Pit Stop, Prospector's Den | Raiders; hostile |
| Scorpions | Monte Carlo Suites, Westside | Raiders preying on Westside |
| Greasers | North Sewers, Freeside | Hostile tribals, small |
| Maud's Muggers | Westside | Wild Wasteland only |
| Zetans | Alien crash site (north) | Wild Wasteland only |
| Happy Trails / Sorrows / Dead Horses / White Legs | Zion Canyon | Honest Hearts; outside the base map |
| Think Tank | Big MT | Old World Blues; outside the base map |
| The Circle | Sierra Madre | Dead Money; outside the base map |

## V.15 Town and settlement meters (not factions, but control-relevant)

Goodsprings, Primm, Novac, Freeside and the Strip each have their own reputation record and their own local
allegiance problem: Goodsprings (Cobb vs. Trudy/Ringo), Primm (no sheriff: NCR, Meyers or Primm Slim), Novac
(Jeannie May's secret, the Legion attack on the motel), Freeside (Kings vs. NCR squatters vs. Van Graffs), the
Strip (House vs. NCR vs. the families). These are the natural "local groups" for a faction-war mod: they are
small, they already have a meter, and they already have a scripted allegiance decision.

---

# PART VI — FLASHPOINTS AT START

| Place | Holder at start | Changes to | Trigger |
|---|---|---|---|
| Nipton | Caesar's Legion (ruins) | — | Already destroyed; Vulpes present on arrival |
| Nelson | Caesar's Legion | — | Taken by Dead Sea before start; NCR in Forlorn Hope |
| Camp Searchlight | NCR (dying) | Legion raid / ghouls | Legion radiological attack on approach |
| Primm | None (Powder Gangers in the Bison Steve) | NCR / Meyers / Primm Slim | "My Kind of Town" |
| NCR Correctional Facility | Powder Gangers | NCR (optional) | "I Fought the Law" |
| Vault 19 | Powder Gangers (Cooke) | — | "Why Can't We Be Friends?" |
| Goodsprings | Goodsprings (Cobb threatening) | — | "Ghost Town Gunfight" |
| Boulder City | NCR + Khans (hostage standoff) | — | "Boulder City Showdown" |
| HELIOS One | NCR | — | Operation Sunburst history; "That Lucky Old Sun" |
| Repconn | Bright Brotherhood + Nightkin | — | "Come Fly With Me" |
| Black Mountain | State of Utobitha | — | "Crazy, Crazy, Crazy" |
| Camp McCarran | NCR | — | Fiends siege, "Three-Card Bounty" |
| Forlorn Hope / Nelson | NCR / Legion facing off | — | "Restoring Hope" |
| Cottonwood Cove | Caesar's Legion | — | "Eye for an Eye" |
| The Fort | Caesar's Legion | — | "Render Unto Caesar" |
| Freeside gates | Kings (influence) | NCR / Kings | "G.I. Blues", "Kings' Gambit" |
| The Tops | Chairmen (Benny) | — | "Ring-a-Ding-Ding" |
| Gomorrah | Omertas | — | "How Little We Know" |
| Ultra-Luxe | White Glove Society | — | "Beyond the Beef" |
| Westside | Cooperative / Militia | — | Scorpions, "The Thorn" |

---


# PART VII — MARKED LOCATIONS BY CONTROLLER (wiki infobox data)

178 marked locations exist; 88 have a controller in the wiki infobox. Grouped below. Towns (Goodsprings, Primm,
Novac) and the Strip interiors usually list no faction because they are independent or House-owned.

### NCR (31)

- 188 Trading Post
- Aerotech Office Park
- Bitter Springs
- Boulder City
- Camp Forlorn Hope
- Camp Guardian
- Camp McCarran
- Camp Searchlight
- East Pump Station
- El Dorado Substation
- Freeside
- Gate to Long 15
- Guardian Peak
- HELIOS One
- Hoover Dam
- Long 15
- Mojave Outpost
- NCR Correctional Facility
- Nelson
- Nipton
- Primm
- Quarry Junction
- Ranger Station Alpha
- Ranger Station Bravo
- Ranger Station Charlie
- Ranger Station Delta
- Ranger Station Echo
- Ranger Station Foxtrot
- Sloan
- Sniper's Nest
- South Cistern

Includes places the NCR has *lost* by the time you arrive: Nipton (Legion), Nelson (Legion), Camp Guardian (lakelurks), Camp Searchlight (Legion attack on approach), NCR Correctional Facility (Powder Gangers).

### Caesar's Legion (13)

- Boat to Dry Wells
- Caesar's Legion Safehouse
- Cottonwood Cove
- Dry Wells
- HELIOS One
- Hoover Dam
- Legate's Camp
- Legion Raid Camp
- Nelson
- Nipton
- Red Rock Canyon
- Techatticup Mine
- The Fort

Legion-held or Legion-present. Nipton and Nelson are already Legion; HELIOS One is only Legion in one late branch.

### Powder Gangers (12)

- Goodsprings
- Hunter's Farm
- Jean Sky Diving
- NCR Correctional Facility
- Nipton
- Powder Ganger Camp East
- Powder Ganger Camp North
- Powder Ganger Camp South
- Powder Ganger Camp West
- Primm
- Vault 19
- Whittaker Farmstead

### Fiends (6)

- Allied Technologies Offices
- Ranger Morales' Corpse
- South Vegas Ruins East Entrance
- South Vegas Ruins West Entrance
- Vault 3
- West Pump Station

### Great Khans (5)

- Boulder City
- Great Khan Encampment
- Makeshift Great Khan Camp
- Novac
- Red Rock Canyon

### Boomers (2)

- Crashed B-29
- Nellis Air Force Base

### Brotherhood of Steel (5)

- 188 Trading Post
- Abandoned BoS Bunker
- Brotherhood of Steel Safehouse
- HELIOS One
- Hidden Valley Bunker

### Followers of the Apocalypse (5)

- 188 Trading Post
- Follower's Outpost
- Followers Safehouse
- Freeside
- New Vegas Medical Clinic

### Vipers (6)

- Bonnie Springs
- El Dorado Gas & Service
- Highway 95 Viper's Encampment
- Horowitz Farmstead
- Raided Farmstead
- Searchlight East Gold Mine

### Jackals (5)

- Bradley's Shack
- Mojave Drive-in
- Nevada Highway Patrol Station
- Nipton Road Pit Stop
- The Prospector's Den

### Enclave Remnants (4)

- Cannibal Johnson's Cave
- Jacobstown
- Novac
- Remnants Bunker

### Crimson Caravan (2)

- Crimson Caravan Company
- Durable Dunn's Sacked Caravan

### Van Graffs (2)

- Durable Dunn's Sacked Caravan
- Freeside

### Gun Runners (2)

- 188 Trading Post
- Gun Runners (Location)

### State of Utobitha (2)

- Black Mountain
- Black Rock Cave

### Scorpions (1)

- Monte Carlo Suites

### Kings (1)

- Freeside

### Jacobstown (1)

- Jacobstown

### Mojave Express (1)

- Primm

### Cassidy Caravans (1)

- Cassidy Caravans Wreckage


---

# PART VIII — WHAT THIS MEANS FOR A FACTION-WAR MOD

## VIII.1 The core finding

Vanilla FNV has **no territory system**. The war is authored as: encounter-zone owners (who spawns), placed NPCs
(who stands there), faction reactions (who shoots whom), and quest state (which dialogue/doors/banners exist). A
mod about the NCR–Legion war plus local groups therefore has to add the missing layer itself: a *control score per
region*, and a mapping from that score onto the six engine layers in Part II.

## VIII.2 A control model that fits the engine

Split the Mojave into ~9-10 regions that match the encounter zones and the roads:

| Region | Anchor | Vanilla holder | Natural second claimant |
|---|---|---|---|
| South / I-15 | Mojave Outpost, Primm, NCR CF | NCR (weak) | Powder Gangers, Legion raids |
| Southeast | Nipton, Legion Raid Camp | Legion | NCR |
| East | Searchlight, Cottonwood Cove | NCR → Legion | Legion |
| Forlorn Hope / Nelson | the two camps | NCR / Legion | each other |
| Novac / Novac Hills | Novac, Ranger Station Charlie, HELIOS | independent + NCR | Legion |
| Vegas West | McCarran, Westside, Aerotech | NCR | Fiends, Omertas |
| Vegas Core | Freeside, the Strip | House / Kings / NCR | Legion (via proxies) |
| Northwest | Red Rock Canyon | Great Khans | NCR, Legion |
| Northeast | Nellis | Boomers | — |
| East Dam | Hoover Dam, the Fort, Legate's Camp | NCR / Legion | each other |

For each region keep `ncr: 0-100`, `legion: 0-100`, and optionally `local: 0-100` (Kings, Khans, Boomers, PG, Fiends).
Then map scores to behaviour, cheapest first:

1. **Patrols / spawns** — enable/disable pre-placed patrol markers or alter the encounter-zone's owner. This is the
   single most legible signal of control and needs no new assets.
2. **Crime and arrest** — cell ownership: the faction that owns the cell sets the bounty. Change owner on capture.
3. **Hostility** — at runtime you cannot rewrite XNAM, but you can `AddToFaction`/`SetFactionRank` individual NPCs,
   which is enough for garrisons, and you can toggle quest conditions for the reaction-dependent dialogue.
4. **Banners and props** — a static/enabled-ref set per phase per region is the standard, cheap way to show a flag
   change.
5. **Reputation** — reuse the existing meters; do not invent a parallel one. `AddReputation` with the existing
   REPU records gives you the Pip-Boy UI, the rank titles, the hit squads and the safehouses for free.

## VIII.3 Balance constraints worth designing around

- **Asymmetry is the premise.** At start the NCR owns roughly two-thirds of the marked map; the Legion owns a
  handful of nodes and keeps its army in Arizona. If you make the Legion symmetric, you delete the reason the Dam
  matters. Better: give the Legion a *supply corridor* (Cottonwood → Nelson → Forlorn Hope → Dam) that the player
  can cut, and make Legion control measured in raids and proxy influence, not map area.
- **The local groups are the real level design.** Kings, Omertas, White Glove, Khans, Boomers, Followers, Westside
  and the Powder Gangers each already own a decision point. A war mod that only moves NCR/Legion flags will feel
  like a scoreboard; the local allegiances are what make a front line feel like a place.
- **The Fiends are the NCR's actual war at start.** Any reinforcement logic that pulls NCR troops east should
  visibly weaken McCarran and the Sharecropper Farms, because that pressure is already established in vanilla.
- **Three Families are not soldiers.** Their combat factions are interior-sized; using them as field armies will
  look wrong. Use them as sabotage, poison and inside jobs (which is what vanilla already does).
- **Brotherhood and Boomers are veto players, not territory holders.** Hidden Valley and Nellis are no-go zones;
  recruiting them is a force multiplier, occupying them should be a late-game operation with heavy cost.

## VIII.4 Minimum viable content set

1. A control quest: per region, a tracked pair of ints, a set of `RegisterForRemoteEvent` kill/trigger watchers, a
   threshold table, and a `SetStage` on cross.
2. Per region and per phase: one patrol marker set, one banner/prop set, one NPC garrison set.
3. One "capture" activity per region (clear the garrison, hold for N in-game hours, a counter-attack wave).
4. News and rumour hooks: Mr. New Vegas lines and NPC barks keyed to control state — cheap, and it is what makes
   the map feel alive.
5. A consequence pass: vendors, safehouses, hit squads and quest availability keyed to the *existing* reputation
   records.

## VIII.5 Technical cautions

- Do not touch the executable. Everything above is ESM/ESP plus scripts.
- Encounter-zone owners are data. Swapping them at runtime needs NVSE; doing it per-phase at author time (duplicate
  zones, enable/disable) is vanilla-safe and usually enough.
- Cell ownership (XOWN) can be changed at runtime through the cell's ownership field; crime faction follows the
  cell owner, so plan crime per phase or bounties will become nonsense mid-war.
- The armour-pair factions (`ArmorNCRFactionNV` / `...Enemy`, etc.) are load-bearing: if you edit the core factions,
  disguise mechanics break. Add, don't replace.
- The 682 FACT records include FO3 leftovers (`MegatonCrimeFaction`, `ArefuFaction`, …). Ignore them; they exist
  because the ESM descends from FO3 data.
- Reputation thresholds are GMST-driven, so per-faction tuning is data, not code. Adding a new reputation faction
  means a REPU record plus a `pReputation` pointer on the FACT.

---

# PART IX — WHAT IS STILL UNKNOWN (needs the ESM)

The decompilation cannot answer these; they live in `FalloutNV.esm` and must be read in FNVEdit/GECK:

1. **Cell ownership (XOWN)** for every exterior/interior cell, and the ownership rank.
2. **Encounter-zone owners and ranks (ECZN → `m_pOwnerForm`, `m_cRank`)** — the real boundary of "NCR country".
3. **NPC faction lists and ranks** (who is in which faction at which rank).
4. **Placed patrol markers and package destinations** (the actual routes, not the camps).
5. **Quest stages that flip world state** (which stages disable which refs) — the existing phase machinery to mimic.
6. **REPU form IDs** for the 8 faction meters and 5 settlement meters (the wiki quotes `001558E6` as a reputation
   record used by scripts; confirm which meter it is).
7. **The Greasers' faction record** — not present under that name in the technical faction table; check whether they
   are `FreesideThugFaction` or a per-cell sub-faction.
8. **"Formerly" qualifiers** in the wiki infoboxes — whether the tag means pre-war, cut content, or start-state.

Method for all of the above: load `FalloutNV.esm` (+ DLCs) in FNVEdit, filter by record signature, export the
fields you need; cross-check each group against `src/fallout_shared/*faction*.cpp` if a script function behaves
unexpectedly.

---

# APPENDIX — SOURCES

**Code (this repo):** `include/TESFaction.h`, `include/TESReputation.h`, `include/EncounterZoneData.h`,
`include/BGSEncounterZone.h`, `include/TESReactionForm.h`, `include/ExtraFactionChanges.h`,
`include/ExtraOwnership.h`, `include/ExtraPlayerCrimeList.h`, `src/tesreputation.cpp`,
`src/fallout_shared/tesfaction.cpp`, `src/bgsencounterzone.cpp`, `src/fallout_shared/tesconditionfunctions.cpp`,
`src/fallout_shared/tesscriptfunctions.cpp`, `src/fallout/ai/actor.cpp`.

**Wiki (fallout.wiki):** `Fallout: New Vegas Factions` (technical FACT table, 682 records),
`Fallout: New Vegas Reputation` (thresholds and ranks), `Mojave Wasteland`, and the per-faction and
per-location pages (infobox `factions`, `owners`, `leaders`), plus `Category:Fallout: New Vegas marked locations`
(178) and the per-faction `Category:<Faction> locations` (NCR 122, Legion 31, Powder Gangers 14, Fiends 4,
Followers 11, Jackals 4, Crimson Caravan 5, Strip 18, Freeside 37).

**Caveat:** the wiki reflects the game as a whole, not strictly the first frame. Part V corrects the obvious cases
(Nipton, Nelson, Searchlight, the CF, Primm); anything borderline is marked in Part VI.


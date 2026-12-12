# MASTER ARCHITECTURE — MOJAVE FRONTLINES

Status: **v0.1 candidate** (not frozen). Decisions in DECISION_LOG.md.

## 1. Runtime target

| Concern | Choice | Why |
|---|---|---|
| Game code | FNV script (ObScript + xNVSE expressions), run by JIP LN Script Runner | FNV has no Papyrus (D-010) |
| Script extender | xNVSE + JIP LN NVSE | Arrays, string ops, timers, form access that vanilla lacks |
| Native plugin | **Deferred** to Phase 5+ | Justified only if script profiling fails; adds ABI/version risk |
| Data authoring | GECK / xEdit | Regions, markers, phase props, quests |
| Build | `fnv_decomp` is research-only | It must never be linked or shipped |

The decompilation is a **specification source**. We do not call reconstructed functions.

## 2. Layering

```
  L4  Interface        Mojave Intelligence Network (map, dossiers, ledger)
  L3  Presentation     banners, garrisons, patrols, occupation props  (GECK refs, enable/disable)
  L2  Runtime kernel   world state, scheduler, operations, battles, succession   (FNV script)
  L1  Data             factions, regions, commanders, phase sets     (.esp records + JSON-ish arrays)
  L0  Engine           FNV 1.4.0.525 + xNVSE + JIP LN
```

Hard rule: **L4 and L3 never mutate state.** They read a snapshot. All mutation flows through L2
APIs so that every change is (a) validated, (b) logged, (c) idempotent on reload.

## 3. Data layers and current adapters

Do not conflate these authored units:

- **Site**: one physical place in the 61-site map. The 54 original rows are in `research/geography/regions.json`; `sim/geography.py` appends the seven Strip/Freeside places without changing original indices. It is now consumed by both `sim/command.py` and `tools/gen_runtime.py`.
- **Sector**: a company-sized set of sites in the command model (`sim/command.py`).
- **Strategic region**: one of the 10 abstract areas in `sim/data.py`, used by `sim/engine.py`.
- **Network**: authored links/routes for supply or another capability; not equivalent to physical adjacency.

The site map and command assignment currently cover the same 61 sites. `sim/site_regions.py` now provides a validated, name-keyed crosswalk from those sites to the 10 strategic regions. Each strategic region has an explicit named site anchor; the other 51 assignments are flagged provisional because the source map has no authored region boundaries. This is geography only: it does not transfer site ownership, adjacency, or simulation state. Shared doctrine and state adapters joining the command model, strategic engine, and runtime remain absent. Python simulations are reference models; they do not write to the game save. Do not describe these models as one authoritative simulation until the state adapters exist and are tested.

## 4. Authoritative state

For the **game runtime**, the source of truth is one versioned set of `_MF...` aux variables owned by the player reference (D-011). Python models remain separate reference simulations until a tested adapter is implemented.

```
World  { version, day, tick, seed, rngState, flags }
Faction{ id, formId, alignment, strength, morale, supply, manpower, relations{} }
Region { id, name, neighbours[], value, owner, control{}, garrison{}, fort, supplyLink,
         contested, lastChange, history[] }
Cmd    { id, name, faction, tier, region, loyalty, experience, alive, superior, subs[] }
Op     { id, type, attacker, defender, region, committed, supplyCost, status, result, day }
Event  { seq, day, type, actors[], region, payload, importance }
```

Constraints: regions ≤ 200, factions ≤ 32, live commanders ≤ 120, events ring-buffered to 256,
operations live ≤ 32. This bounds save size and per-tick cost.

## 5. Tick model

- **Macro tick**: every 6 in-game hours (a `SetGameMainLoopCallback` that compares `GameDaysPassed`), one simulation step.
- **Region reconciliation**: on cell change into a region, read state, apply phase, then hand
  control back to the abstract sim on exit. Never simulate a battle twice (guarded by `op.status`).
- **Player presence**: while the player is inside a region, that region's ops resolve through
  *observed* combat outcomes reported by quest scripts, not the abstract resolver.
- Determinism: all randomness through one LCG seeded from `world.seed`, state saved, so reload
  reproduces the same future.

## 6. Control model

Per region: `control[faction] : int 0..100`. Owner = faction with control ≥ 50 and strictly
greatest. Contested if two factions both ≥ 30. Conquest requires winning an operation; the reference
simulation then spends 20% of committed strength securing the site and locks it against re-assault for
14 in-game days. A patrol passing through never flips control. Runtime parity must be validated separately.

## 7. Persistence

- State serialised to indexed aux variables (floats, strings, refs), written to the xNVSE co-save.
- Version field + migration function per schema bump. Refuse to load a newer version.
- Event log stores `seq` monotonic; replay guards compare `lastAppliedSeq`.
- Checkpoints: JSON snapshots in `checkpoints/` for the reference sim.

## 8. Failure policy

Every state mutation returns a result code. Invalid region/faction/commander → no-op + log, never
throw. Missing form → mark faction `FORM_MISSING`, exclude from sim, surface in diagnostics.

## 9. What we explicitly do not do

- No unlimited actor spawning; no battles spawned in the player's view.
- No per-frame scripts; no global actor scans per tick.
- No editing of base-game records that other mods depend on (see RISK_REGISTER R-04).

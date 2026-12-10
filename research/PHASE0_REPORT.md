# PHASE 0 REPORT — RECONNAISSANCE AND FEASIBILITY

> **Superseded in part (D-010, 2026-12-10):** every mention of Papyrus below is wrong. FNV has no Papyrus.
> The runtime is FNV script + xNVSE + JIP LN. The rest is kept for history.

Date 2026-12-10 · Status: draft (pending T-001..T-003) · Author: development director

## 1. Method

Three inputs, in order of authority:

1. **`fnv_decomp`** (byte-exact decompilation of `FalloutNV.exe` 1.4.0.525) — engine semantics.
2. **The Fallout Wiki** — content: factions, form IDs, placements, reputation thresholds.
3. **The reference kernel** (`sim/`) — executable specification of the simulation rules we intend to run
   in Papyrus. It exists so that rules can be tested here, deterministically, before any runtime code.

Nothing in this report is a guess about engine behaviour: every engine claim traces to a class or function in
the tree. Content claims are wiki-sourced and marked where the start state differs from the wiki's general view.

## 2. What the engine actually provides

The single most consequential finding of Phase 0: **FNV has no territory system.** Control is emergent from six
independent data layers (full detail in `research/factions/LORE.md` Part II):

| Layer | Data | Runtime API | What it really controls |
|---|---|---|---|
| Faction | FACT: reaction list (XNAM), crime values, rep link | fully scriptable | who is hostile to whom |
| Cell ownership | XOWN via `ExtraOwnership::pOwner` | partially | theft, bounty jurisdiction |
| Encounter zone | `EncounterZoneData::m_pOwnerForm` | **not exposed** | which faction's spawns appear |
| Actor membership | per-actor faction list + rank | `AddToFaction`, `SetFactionRank` | individual allegiance |
| Reaction form | `TESReactionForm::m_kReactionList` | read via `GetFactionReaction` | ally/enemy graph |
| Reputation | REPU: Fame/Infamy, GMST thresholds | `AddReputation` etc. | player standing, safehouses, hit squads |

Consequence: a territory war mod cannot "set owners" and expect the world to change. It must **drive the layers
that are scriptable** (actor membership, enabled refs, reputation, crime) and **simulate** the rest. That is an
architecture decision, not a workaround — it is also why vanilla FNV's war is authored through quests.

## 3. Integration decision

| Option | Verdict | Reasoning |
|---|---|---|
| Papyrus only (vanilla) | insufficient | no arrays with arbitrary indexing, no clean persistence, no timers shorter than 5 s reliably |
| **Papyrus + xNVSE + JIP LN** | **selected** | arrays, string ops, game-time timers, form lookup; widely deployed; no ABI risk |
| Native NVSE plugin (C++) | deferred | best performance, but MSVC toolchain + ABI/version pinning + no way to test here |
| EXE patching / decomp linkage | rejected | unshippable, version-locked, violates the decomp's own CC0 intent |

The kernel design therefore assumes: arrays of ints/floats/strings, a game-time timer at 6 h, and no per-frame work.

## 4. Simulation model (normative, tested)

Implemented in `sim/` and covered by 9 unit tests (`TEST_RESULTS.md`):

- **Regions**: ≤200 authored units with a control share per faction that sums to 100. Owner = highest share ≥ 50;
  an occupier keeps the region until displaced to zero. Contested when a second faction ≥ 30.
- **Conquest in stages**: a win moves ~25–35 share points, not the whole region. Wars therefore produce fronts,
  not one-battle flips. (Observed: 180 simulated days produced 373 events and a genuine NCR–Legion stalemate.)
- **Operations** take 2 ticks (12 h) to resolve; they consume supply; failure costs 20–35 % of the committed force.
- **Battles**: strength × morale × commander experience × supply vs garrison × fortification × morale × supply,
  with seeded noise. Deterministic under a fixed seed, reproducible across save/load.
- **Commanders**: 32 seeded from the lore (Hsu, Moore, Hanlon, Caesar, Lanius, Vulpes, Papa Khan, House, …).
  Death chance 7 % per battle; succession by weighted loyalty/experience/rank, never "strongest wins".
- **Bounded state**: 200 regions, 32 factions, 120 commanders, 256 events (ring buffer), 32 live ops.

Emergent result worth noting: in the 180-day demo **Mr. House becomes the strongest power** (70 strength) because
his aggression is low (0.15) and the Strip is fortified — the NCR and Legion grind each other down. That is exactly
the kind of unintended-but-coherent outcome the simulation should produce. It is also a balance signal: House's
securitrons must not be allowed to snowball into a conventional army.

## 5. Feasibility verdict by subsystem

| Subsystem | Verdict | Approach | Main risk |
|---|---|---|---|
| Faction registry / alignment | feasible | Papyrus arrays | none |
| Region control + contest | feasible | authored regions, kernel above | trigger authoring effort |
| Off-screen battles | feasible | 6 h abstract tick | tuning |
| On-screen battles | feasible, limited | pre-placed phase refs, enable/disable; ≤12 actors per side | engine AI, performance |
| Command hierarchy / succession | feasible | kernel data + named refs for key NPCs | binding names to real refs |
| Nemesis memory | feasible | bounded per-character history | save size |
| Supply / logistics | feasible (abstract) | numbers only, no convoy actors | player legibility |
| Diplomacy | feasible | relation matrix | must not contradict vanilla quests |
| Environmental occupation | feasible | authored phase sets per region | asset volume |
| Dynamic NPC population | **limited** | pre-placed variants only; no runtime spawning | save bloat, AI load |
| Strategic map UI | **hard** | FNV UI is Scaleform SWF; needs custom .swf work | scope, compatibility with UI mods |
| Save/load integrity | feasible | versioned blob + monotonic seq | schema migration |
| Performance | medium risk | 6 h tick, bounded loops | unmeasured without the game |

The UI is the largest hidden cost in the directive. Recommendation: Phase 2 ships a **terminal/holotape text
interface** (zero SWF risk), and the graphical Mojave Intelligence Network is deferred to Phase 6 with its own
spike. A strategic map is not a prerequisite for a working war simulation.

## 6. What is still unknown (needs the game)

1. Cell ownership (XOWN) and encounter-zone owners/ranks for the Mojave — needed to seed initial control truthfully.
2. Placed patrol markers and package routes — needed for believable on-screen movement.
3. REPU form IDs for the 8 faction + 5 settlement meters.
4. Real Papyrus timings under load (T-003).
5. Everything visual (no vision-capable model is registered in this environment).

## 7. Exit criteria status

| Criterion | Status |
|---|---|
| Engine control model documented | done |
| Faction dataset (68 IDs) + reputation thresholds | done |
| Region hypothesis + 88 controlled locations classified | done |
| Reference kernel with tests | done (9/9) |
| xNVSE capability audit | running (T-001) |
| Warfare-mod survey | running (T-002) |
| Papyrus budget | queued (T-003 — subagent concurrency limit 2) |
| Architecture review | pending |

## 8. Recommendation

Proceed to Phase 1 (Papyrus kernel skeleton + debug terminal) as soon as T-001 confirms the array/persistence
surface. Do **not** start with the map UI or with dynamic spawning; both are the two places where this class of mod
usually dies.

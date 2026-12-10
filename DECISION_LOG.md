# DECISION LOG

## D-001 — Decompilation is a specification, not a dependency
Date 2026-12-10. We read `fnv_decomp` for behaviour and addresses; we never link it, ship it, or
call reconstructed functions from a mod. Alternatives: (a) patch the EXE with reconstructed code —
rejected, illegal-ish, version-locked, unshippable; (b) ignore it — rejected, it is the only
authoritative source for engine semantics.
Consequence: every engine claim in our docs carries a file/address citation.

## D-002 — Papyrus + xNVSE first; native plugin only on evidence
Date 2026-12-10. The kernel ships as Papyrus quest scripts. A C++ NVSE plugin is a Phase 5+
option gated on profiling. Alternatives: native-first (fast but high ABI risk, harder for
contributors, needs MSVC CI), F4SE-style injection (out of scope).
Consequence: state must be compact (see D-005) and all hot paths batched on a 6h tick.

## D-003 — One authoritative state, presentation reads snapshots
Date 2026-12-10. UI and world props never write state. This is what makes reload idempotence
provable. Alternative: let quests write wherever — rejected, produces duplicated battles.

## D-004 — Regions are authored, not derived
Date 2026-12-10. We do not compute territory from cell ownership at runtime (engine gives no cheap
API, and cells are inconsistent). A fixed set of ≤200 authored regions with trigger volumes is the
unit of control. Encounter-zone/ownership data is used only to *seed* initial control.

## D-005 — Bounded state, ring-buffered events
Date 2026-12-10. Hard caps: 200 regions, 32 factions, 120 commanders, 256 events, 32 live ops.
Rationale: Papyrus save size and per-tick cost. Alternative: unbounded history — rejected.

## D-007 — An occupier keeps a region until displaced
Date 2026-12-10. If no faction holds ≥50 share but the current owner still has presence, ownership persists and the
region is flagged contested. Alternative: ownership drops to "uncontrolled" at 49 % — rejected, it produces
nonsense like an unowned Strip after one repulsed assault.

## D-008 — Control is a share, not a score
Date 2026-12-10. Control values are normalised to sum ≈100 whenever they exceed it, so a region is always a
zero-sum contest. Alternative: unbounded influence — rejected, it let two factions hold 94 and 88 simultaneously.

## D-009 — Subagents are role-prompted, not model-routed
Date 2026-12-10. The delegation tool ignores provider/model arguments (verified by probe: every child reports
deepseek-v4.1-flash). We keep the specialist role prompts from the directive, but do not claim model diversity.
Concurrency is capped at 2 children, so the backlog must be scheduled, not fired in one batch.

## D-006 — Deterministic RNG in the state blob
Date 2026-12-10. One LCG, state saved with the world. Guarantees reload reproduces the same
future, which is required by Test H (save integrity). Alternative: engine `GetRandomPercent` —
rejected, not reproducible across saves.

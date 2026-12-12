# RISK REGISTER

Scoring: likelihood × impact, 1–5 each.

| ID | Risk | L | I | Score | Mitigation | Owner |
|---|---|---|---|---|---|---|
| R-01 | No game/GECK in this environment → all runtime code is unvalidated until user tests | 5 | 5 | 25 | Keep runtime surface tiny; ship a test harness .esp with self-checks; user runs a 10-min validation script | manager |
| R-02 | FNV script too slow for the kernel at scale | 3 | 4 | 12 | 6h tick, bounded state, batched loops; T-003 measures budget; plugin escape hatch (D-002) | arch |
| R-03 | Save bloat / corruption from large arrays | 3 | 5 | 15 | Hard caps (D-005), ring buffers, versioned blob, refuse newer schema | arch |
| R-04 | Conflicts with base-game quests and other mods editing the same cells | 4 | 4 | 16 | Never edit vanilla records; additive refs only; load-order-independent IDs; document conflicts | compat |
| R-05 | Essential NPC death breaks main quest | 3 | 5 | 15 | Protect `IsEssential` and quest-critical refs; succession uses protected pools | qa |
| R-06 | Duplicate battles after reload | 3 | 4 | 12 | Monotonic event seq + op status guard (D-003, D-006) | arch |
| R-07 | Spawned actors tank performance | 4 | 3 | 12 | Pre-placed phase sets, enable/disable only, hard actor caps per region | impl |
| R-08 | xNVSE/JIP API drift breaks the mod | 2 | 3 | 6 | Pin minimum versions, feature-detect at runtime, degrade gracefully | impl |
| R-09 | Scope creep across 8 phases | 5 | 4 | 20 | Phase gates with written exit criteria; prototype-first (Phase 2) | manager |
| R-10 | Faction IDs wrong / sub-faction misuse | 2 | 4 | 8 | Dataset cites wiki + decomp; validate FormIDs in xEdit before shipping | data |
| R-11 | Vision tasks impossible (no vision model) | 4 | 2 | 8 | Defer all visual QA; user supplies text descriptions or enables a vision model | manager |
| R-12 | Token budget exhaustion mid-project | 3 | 3 | 9 | Checkpoints after every work item; resumable backlog; no redundant delegation | manager |
| R-13 | Territory flips constantly (baseline about 65 conquests per 180 days after the original 7-day lock) | 5 | 4 | 20 | Reference sim now uses a 14-day lock plus 20% committed-strength occupation cost; 50-seed result: median 45 conquests/180 days. Rebalance after broader-region model and in-game telemetry | manager |
| R-14 | Runtime relies on JIP behaviour read from source (repo head 57.30, 2024-05), never run in game | 4 | 4 | 16 | Probes passed 2026-12-10 (JIP 57.30): load, persistence, timer | manager |

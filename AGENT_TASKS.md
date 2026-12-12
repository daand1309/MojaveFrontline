# AGENT TASKS

| ID | Status | Who | Task | Output |
|---|---|---|---|---|
| T-001 | COMPLETE (partial scope) | Sonnet 5.5 | xNVSE/JIP audit, persistence and loading | `research/nvse/NVSE_CAPABILITY_AUDIT.md` |
| T-002 | BACKLOG | - | Warfare-mod survey | `research/warfare/MOD_SURVEY.md` |
| T-003 | BLOCKED (in-game timing) | - | Script runtime budget | `research/persistence/SCRIPT_RUNTIME_BUDGET.md` |
| T-004 | REVIEW | Sonnet 5.5 (self) | Kernel review; independent review still wanted | `reports/REPOSITORY_RECOVERY.md` |
| T-005 | BACKLOG | - | Architecture review: save migration, determinism | `reports/REVIEW_ARCH_V01.md` |
| T-006 | BACKLOG | - | Visual inspection | - |
| T-007 | COMPLETE | user | Run `runtime/` probe in a game copy with xNVSE + JIP LN | `TEST_RESULTS.md` |
| T-008 | COMPLETE (Python-tested; runtime parity pending) | manager | 14-day occupation lock + 20% committed-strength occupation cost; 50-seed balance check | `sim/`, `TEST_RESULTS.md` |
| T-009 | BACKLOG | - | FNV decomp capability audit (actors, cells, navmesh, UI, save) | `research/engine/` |
| T-010 | BACKLOG | - | Mojave route atlas from ESM cells and navmeshes | `research/geography/` |
| T-011 | BACKLOG | - | Quest-usage audit of named commanders (D-012) | `sim/data.py` |
| T-012 | COMPLETE (Python-tested; in-game unverified) | manager | Share the 61-site physical map between command simulation and runtime generator; keep appended indices stable; assign new sites to command regions | `sim/geography.py`, `sim/command.py`, `tools/gen_runtime.py`, `tests/test_sites.py` |
| T-013 | PARTIAL (crosswalk complete; state adapter remains backlog) | manager | Define and validate the site-to-strategic-region crosswalk and later state adapter; do not merge model semantics implicitly | `research/geography/site_strategic_regions.json`, `sim/site_regions.py`, `tests/test_site_regions.py` |
| T-014 | PARTIAL (catalog Python-tested; in-game/browser validation pending) | manager | Expose static site/faction/command/strategic metadata to the read-only map without changing the `/state` contract | `tools/map_server.py`, `tests/test_runtime.py` |
| T-015 | COMPLETE (read-only audit; in-game items remain open) | Haiku ×2 + manager validation | Audit runtime/save parity and directive/world-system coverage; verify actionable findings and record priorities | `reports/AUDIT_2026-12-12.md` |

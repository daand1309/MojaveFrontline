# AGENT TASKS

Format: `T-### | status | agent | scope | output | started`

T-001 | **running** | GLM (`deepai/glm-5.3-flash`) | xNVSE + JIP LN NVSE function inventory relevant to
      the kernel: arrays, timers, form lookup, faction functions, string persistence, save hooks |
      `research/nvse/NVSE_CAPABILITY_AUDIT.md` | 2026-12-10

T-002 | **running** | Qwen (`deepai/qwen-3.8-flash`) | survey of FNV dynamic-warfare / spawn / faction
      mods (Endless Warfare, Dynamic Encounters, Factions Reloaded, War Never Changes, etc.):
      approach, limits, compatibility failures | `research/warfare/MOD_SURVEY.md` | 2026-12-10

T-003 | **running** | GLM (`deepai/glm-5.3-flash`) | Papyrus performance budget: array sizes, timer
      cadence, save bloat, known limits of large persistent arrays | `research/persistence/PAPYRUS_BUDGET.md`
      | 2026-12-10

T-004 | queued | Qwen | independent review of `sim/` reference kernel vs MASTER_ARCHITECTURE |
      `reports/REVIEW_SIM_V0.md` | —

T-005 | queued | Luna | architecture review: save migration strategy + tick determinism |
      `reports/REVIEW_ARCH_V01.md` | —

T-006 | blocked | Vision | visual inspection of GECK placement (no vision model registered) | — | —

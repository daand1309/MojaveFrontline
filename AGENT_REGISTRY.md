# AGENT REGISTRY

Verified 2026-12-10 via `orchestrator_capabilities`. Cost classification: **not independently
verifiable from inside the session** → treated as account-metered (`METERED-UNVERIFIED`).

| Alias | Model id | Verified available | Vision | Role | Cost class | State |
|---|---|---|---|---|---|---|
| Luna | `deepai/gpt-6-luna` | yes | assumed, unverified | large-codebase / architecture | METERED-UNVERIFIED | idle |
| Haiku | `deepai/claude-haiku-5-5` | yes | **unverified** | GUI / interface | METERED-UNVERIFIED | idle |
| GLM | `deepai/glm-5.3-flash` | yes | no | general implementation | METERED-UNVERIFIED | idle |
| Qwen | `deepai/qwen-3.8-flash` | yes | no | independent review / tests | METERED-UNVERIFIED | idle |
| Muse | `deepai/muse-ember` | yes | no | creative / systems design | METERED-UNVERIFIED | idle |
| Vision | — | **none registered** | — | image analysis | — | unavailable |

Facts:
- `appOwnedSubagents: true`, `maxBatchThreads: 20`, `scheduledTasks: true`.
- Disabled providers: codex, cursor, grok, opencode, antigravity, muse-code, pi.
- No model in the catalog declares vision support. The directive's vision role is therefore
  **blocked** until a vision-capable model is registered. All image tasks stay pending.

Policy actually applied: dispatch only task-scoped research with a written output path; no agent
may touch another's files; no agent edits `src/` or `architecture/` without a task id.

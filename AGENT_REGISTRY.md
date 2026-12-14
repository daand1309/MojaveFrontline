> **Superseded (2026-12-14):** the user's later rule is "Use Claude exclusively", and no paid or metered resource
> without approval. Do not dispatch the non-Claude agents or routes listed here.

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

**Finding (2026-12-10, verified by probe): the delegation tool ignores provider/model overrides.**
Every child run reports `providerInstanceId: deepai-deepseek`, `model: deepseek-v4.1-flash`, whatever is
requested. Specialist roles are therefore **prompt-scoped, not model-scoped** in this environment: we can assign
"act as GLM/Qwen/Muse" personas but not actually run those models through `delegate_task`.
Consequence: the directive's model-routing table is recorded as **intent only** until the tool supports targeting.

Facts:
- `appOwnedSubagents: true`, `maxBatchThreads: 20`, `scheduledTasks: true`.
- **Concurrency limit observed: 2 simultaneous DeepAI subagents** ("Two DeepAI subagents or launched threads are
  already active"). Tasks beyond that must queue.
- Disabled providers: codex, cursor, grok, opencode, antigravity, muse-code, pi.
- No model in the catalog declares vision support. The directive's vision role is therefore
  **blocked** until a vision-capable model is registered. All image tasks stay pending.

Policy actually applied: dispatch only task-scoped research with a written output path; no agent
may touch another's files; no agent edits `src/` or `architecture/` without a task id.

## 2026-12-10 update (supersedes the DeepAI table above)
Manager: Claude Sonnet 5.5 (`claude-sonnet-5-5`). Claude-native subagents are available; they draw on the
user's Pro plan limits (extra usage is disabled, so no extra charge). Used so far: two `web-fetch` runs.
No external providers.

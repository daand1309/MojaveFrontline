> **Superseded (2026-12-14):** the user's later rule is "Use Claude exclusively", and no paid or metered resource
> without approval. Do not dispatch the non-Claude agents or routes recorded here.

# COST TRACKER

No cost figures are recorded because none are observable from inside the session.
All subagent use is classified `METERED-UNVERIFIED` and is authorised by the user's standing
directive for autonomous development.

| # | Agent | Model | Task | Class | Approved by | Result |
|---|---|---|---|---|---|---|
| 1 | GLM | glm-5.3-flash | T-001 NVSE audit | METERED-UNVERIFIED | standing directive | running |
| 2 | Qwen | qwen-3.8-flash | T-002 mod survey | METERED-UNVERIFIED | standing directive | running |
| 3 | GLM | glm-5.3-flash | T-003 Papyrus budget | METERED-UNVERIFIED | standing directive | running |

Rule: if the account reports exhaustion or the user says stop, halt dispatch immediately.

2026-12-10: managed by Claude Sonnet 5.5 on the user's Pro plan, extra usage disabled. At takeover: 5-hour window
69%, weekly 73%. Two `web-fetch` subagent runs (~75k subagent tokens). No money cost observable.

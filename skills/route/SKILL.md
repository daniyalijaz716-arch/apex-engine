---
name: route
description: Pick the model or lane for a piece of work before spawning a subagent or delegating - Sonnet by default, Opus only for hard reasoning, Haiku for bulk extraction, Codex/Gemini via lane for second opinions or when Claude's allowance is short.
---

# Route

Subagents already default to Sonnet 5.5 (`CLAUDE_CODE_SUBAGENT_MODEL` in settings.json).
Decide per call; the allowance is the constraint (5-hour limit hit 12 times on 10-11 Dec 2026).

| Work | Route |
|---|---|
| Search, read, collect, draft, routine edits, tests | Agent with no `model` (Sonnet) |
| Bulk extraction or classification over many rows | Agent `model: "haiku"` |
| Hard reasoning: architecture, money models, a review that gates a release, a bug two fixes failed on | Agent `model: "opus"` |
| Independent second opinion, or Claude allowance short | `~/.claude/bin/lane codex "<self-contained task>"` |
| Whole research task off Claude's allowance | `lane agy "<task>"` (once installed and signed in) |
| Any lane that is up | `lane any "<task>"` - skips stopped, capped and limit-parked lanes |

Rules:
- Give a lane a self-contained task: it has no memory, files or connectors of ours. Never put
  client names, personal data or credentials in a lane task.
- `lane status` shows today's calls, caps and parked lanes. Exit 75 = stopped, capped or
  parked: route elsewhere, never retry the same lane.
- `~/.claude/APEX_STOP` is the owner's emergency stop for every lane. Never remove it or work around it.
- Fan-out: say the agent count and model before spawning more than 3.

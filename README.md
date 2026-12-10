# apex-engine

A small control layer for running Claude Code alongside other model CLIs on one machine: one door for every delegated model call, with hard limits held in code rather than in a prompt.

| File | What it does |
|---|---|
| `bin/lane` | Runs a task on a model lane: `codex`, `agy`, `claude`, or `any` for the first lane that's up. Each lane has a daily call cap and one retry. A provider usage limit parks the lane for an hour, and sign-in errors are never retried. Creating the file `~/.claude/APEX_STOP` stops every lane at once. The log records the lane, return code and duration, never the task text. |
| `bin/mission.py` | Multi-step missions. Each step's output is saved before the step is marked done, so a crash or limit loses at most the step in flight, and a rerun never repeats a finished step. A step whose lane is down goes to `lane any`, carrying the earlier steps' outputs. |
| `bin/council` | Asks several lanes the same question blind, then shuffles and relabels the answers A/B/C for a synthesiser, which weighs the evidence rather than the brand. Needs at least two answers. |
| `bin/revenue.py` | A cash-basis book of money in, measured against a monthly floor. Only settled money counts, and settling needs evidence. It uses Decimal throughout and never converts currency itself. |
| `bin/mission-control.py` | A read-only local HTML page that shows revenue, lanes, missions, recent lane calls and the latest weekly scorecard together. |
| `skills/route/SKILL.md` | A Claude Code skill that picks a model or lane for each piece of work. |

## Requirements

- Windows with Git Bash, or any POSIX shell.
- Python 3.12 or later.
- The CLIs you want as lanes: `claude`, and optionally `codex` and `agy`.

The scripts expect to live in `~/.claude/bin`, and the skill in `~/.claude/skills/route`.

## Limits

- **Daily caps per lane:** set in the `CAP` line at the top of `bin/lane`.
- **Environment variables:**
  - `LANE_TIMEOUT` (default 900 s).
  - `LANE_ORDER` for `any`.
  - `LANE_MODEL`, `LANE_MAX_TURNS` and `LANE_MAX_USD` for the claude lane.
- **The codex lane** calls `cx exec`, a local wrapper around `codex exec`. Point it at your own command.
- **The revenue floor:** `TARGET_USD` in `bin/revenue.py`.

There is no licence yet, so all rights are reserved.

"""mission - durable multi-step work that survives a session end (APEX Phases 5b and 8).

  py -I mission.py new <id> "<goal>" [lane]   steps from stdin, one per line (lane: any|claude|codex|agy)
  py -I mission.py run <id> [--max-steps N]   run pending steps in order; resumes where it stopped
  py -I mission.py run-all                    every active mission (the scheduled runner calls this)
  py -I mission.py status [<id>]

State: ~/.claude/missions/<id>/mission.json, plus out/<step>.md per finished step. A step is
marked done only after its output is on disk, so a stop at any point (session end, provider
limit, kill switch, crash) loses at most the step in flight, and a rerun never repeats a
finished step. Every model call goes through bin/lane: its caps, kill switch and limit parking
apply. Continuity: when a step's lane is stopped, capped or limit-parked (exit 75), the step is
handed to `lane any`, which picks the next lane that is up, with the previous steps' outputs
in the task, so the new lane continues from the checkpoint rather than starting over.
"""
from __future__ import annotations

import datetime as dt
import json
import pathlib
import subprocess
import sys

HOME = pathlib.Path.home()
ROOT = HOME / ".claude" / "missions"
LANE = HOME / ".claude" / "bin" / "lane"
BASH = r"C:\Program Files\Git\bin\bash.exe"
CONTEXT_CHARS = 4000  # per earlier step, so a long mission cannot blow a lane's context


def now() -> str:
    return dt.datetime.now().strftime("%Y-%m-%d %H:%M:%S")


def load(mid: str) -> tuple[pathlib.Path, dict]:
    d = ROOT / mid
    f = d / "mission.json"
    if not f.exists():
        sys.exit(f"mission: no mission '{mid}' under {ROOT}")
    return d, json.loads(f.read_text(encoding="utf-8"))


def save(d: pathlib.Path, m: dict) -> None:
    tmp = d / "mission.json.tmp"
    tmp.write_text(json.dumps(m, indent=2), encoding="utf-8")
    tmp.replace(d / "mission.json")  # atomic: a crash mid-write never leaves half a state file


def new(mid: str, goal: str, lane: str = "any") -> None:
    d = ROOT / mid
    if (d / "mission.json").exists():
        sys.exit(f"mission: '{mid}' exists; pick another id")
    steps = [s.strip() for s in sys.stdin.read().splitlines() if s.strip()]
    if not steps:
        sys.exit("mission: no steps on stdin")
    (d / "out").mkdir(parents=True)
    save(d, {"id": mid, "goal": goal, "status": "active", "created": now(),
             "steps": [{"n": i, "task": t, "lane": lane, "status": "pending"} for i, t in enumerate(steps, 1)]})
    print(f"mission {mid}: {len(steps)} steps, lane {lane}")


def lane_call(lane: str, task: str) -> tuple[int, str, str]:
    p = subprocess.run([BASH, str(LANE), lane, task], capture_output=True, text=True,
                       encoding="utf-8", errors="replace")
    return p.returncode, p.stdout, p.stderr


def run(mid: str, max_steps: int | None = None) -> int:
    d, m = load(mid)
    if m["status"] != "active":
        print(f"mission {mid}: {m['status']}, nothing to run"); return 0
    ran = 0
    for s in m["steps"]:
        if s["status"] == "done":
            continue
        if max_steps is not None and ran >= max_steps:
            print(f"mission {mid}: stopped after {ran} step(s) by --max-steps"); return 0
        prior = "\n\n".join(
            f"[Step {p['n']} result]\n" + (d / "out" / f"{p['n']}.md").read_text(encoding="utf-8")[:CONTEXT_CHARS]
            for p in m["steps"] if p["status"] == "done")
        task = (f"Mission goal: {m['goal']}\n\n" + (f"Results of earlier steps:\n{prior}\n\n" if prior else "")
                + f"Your step ({s['n']} of {len(m['steps'])}): {s['task']}\nReturn only this step's result.")
        rc, out, err = lane_call(s["lane"], task)
        used = s["lane"]
        if rc == 75 and s["lane"] != "any":  # continuity: that lane is stopped, capped or parked
            print(f"mission {mid}: step {s['n']} lane '{s['lane']}' unavailable; handing off via lane any")
            rc, out, err = lane_call("any", task)
            used = "any"
        if rc != 0 or not out.strip():
            s["status"] = "pending"; s["last_error"] = (err.strip().splitlines() or ["no output"])[-1][:300]
            s["last_try"] = now(); save(d, m)
            print(f"mission {mid}: step {s['n']} not done ({s['last_error']}); will resume here")
            return 75 if rc == 75 else 1
        (d / "out" / f"{s['n']}.md").write_text(out, encoding="utf-8")  # output first ...
        s.update(status="done", finished=now(), lane_used=used); s.pop("last_error", None)
        save(d, m)                                                       # ... then mark done
        ran += 1
        print(f"mission {mid}: step {s['n']} done via {used}")
    m["status"] = "done"; m["finished"] = now(); save(d, m)
    print(f"mission {mid}: complete")
    return 0


def run_all() -> int:
    worst = 0
    for f in sorted(ROOT.glob("*/mission.json")):
        if json.loads(f.read_text(encoding="utf-8")).get("status") == "active":
            worst = max(worst, run(f.parent.name))
    return worst


def status(mid: str | None = None) -> None:
    for f in sorted(ROOT.glob(f"{mid or '*'}/mission.json")):
        m = json.loads(f.read_text(encoding="utf-8"))
        done = sum(s["status"] == "done" for s in m["steps"])
        print(f"{m['id']:24s} {m['status']:7s} {done}/{len(m['steps'])} steps  goal: {m['goal'][:60]}")
        for s in m["steps"]:
            extra = s.get("lane_used") or s.get("last_error", "")
            print(f"   {s['n']:2d} {s['status']:7s} {s['task'][:60]:60s} {extra}")


if __name__ == "__main__":
    a = sys.argv[1:]
    if not a:
        sys.exit(__doc__)
    if a[0] == "new":
        new(a[1], a[2], a[3] if len(a) > 3 else "any")
    elif a[0] == "run":
        sys.exit(run(a[1], int(a[3]) if len(a) > 3 and a[2] == "--max-steps" else None))
    elif a[0] == "run-all":
        sys.exit(run_all())
    elif a[0] == "status":
        status(a[1] if len(a) > 1 else None)
    else:
        sys.exit(__doc__)

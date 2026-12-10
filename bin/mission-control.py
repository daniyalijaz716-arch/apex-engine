"""mission-control - one local page for the whole setup (APEX Phase 11).

  py -I mission-control.py          write ~/.claude/learning/mission-control.html and print its path

Read-only: it runs the existing status commands and puts their output on one page, so
there is a single place to look rather than five. Nothing here decides or changes anything.
The page holds local figures, so it stays local: never published, never mirrored.
"""
from __future__ import annotations

import datetime as dt
import html
import pathlib
import subprocess

HOME = pathlib.Path.home()
BIN = HOME / ".claude" / "bin"
LEARN = HOME / ".claude" / "learning"
OUT = LEARN / "mission-control.html"


def run(*cmd: str) -> str:
    try:
        p = subprocess.run(cmd, capture_output=True, text=True, timeout=120, encoding="utf-8", errors="replace")
        return (p.stdout + p.stderr).strip() or "(no output)"
    except (OSError, subprocess.TimeoutExpired) as e:
        return f"FAILED: {e}"


def tail(path: pathlib.Path, n: int) -> str:
    if not path.exists():
        return "(none yet)"
    return "\n".join(path.read_text(encoding="utf-8", errors="replace").splitlines()[-n:])


def main() -> None:
    stop = (HOME / ".claude" / "APEX_STOP").exists()
    weekly = sorted((LEARN / "weekly").glob("*.md"))
    sections = [
        ("Revenue (floor USD 2,000 settled net a month, no cap)", run("py", "-I", str(BIN / "revenue.py"), "report")),
        ("Lanes (daily caps)", run("bash", str(BIN / "lane"), "status")),
        ("Missions", run("py", "-I", str(BIN / "mission.py"), "status")),
        ("Last 15 lane calls (time, lane, attempt, rc, secs)", tail(LEARN / "lanes.log", 15)),
        ("Last 10 corrections captured", tail(LEARN / "corrections.log", 10)),
        (f"Latest weekly scorecard ({weekly[-1].stem if weekly else 'none'})", weekly[-1].read_text(encoding="utf-8") if weekly else "(none yet)"),
    ]
    kill = ('<p class="stop">KILL SWITCH ON: ~/.claude/APEX_STOP exists; lanes and missions are stopped.</p>' if stop
            else '<p class="ok">Kill switch off. To stop every lane and mission: create ~/.claude/APEX_STOP.</p>')
    body = "\n".join(f"<section><h2>{html.escape(t)}</h2><pre>{html.escape(s)}</pre></section>" for t, s in sections)
    OUT.parent.mkdir(parents=True, exist_ok=True)
    OUT.write_text(f"""<!DOCTYPE html>
<html lang="en"><head><meta charset="utf-8"><title>Mission Control</title>
<style>
body{{font:14px/1.45 system-ui,sans-serif;max-width:1100px;margin:24px auto;padding:0 16px;color:#1a1a1a;background:#fafafa}}
h1{{font-size:22px;margin:0 0 4px}} h2{{font-size:15px;margin:0 0 8px}} .when{{color:#666;margin:0 0 16px}}
section{{background:#fff;border:1px solid #ddd;border-radius:8px;padding:12px 16px;margin:0 0 14px}}
pre{{margin:0;white-space:pre-wrap;font:12.5px/1.4 ui-monospace,Consolas,monospace}}
.stop{{background:#fde8e8;border:1px solid #e0a0a0;padding:8px 12px;border-radius:6px}}
.ok{{background:#e9f6ec;border:1px solid #a8d5b3;padding:8px 12px;border-radius:6px}}
</style></head><body>
<h1>Mission Control</h1><p class="when">Built {dt.datetime.now():%Y-%m-%d %H:%M} Rebuild: py -I ~/.claude/bin/mission-control.py</p>
{kill}
{body}
</body></html>
""", encoding="utf-8")
    print(OUT)


if __name__ == "__main__":
    main()

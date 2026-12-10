"""revenue - the one book for money in, and the monthly target it is measured against (APEX Phase 10).

  py -I revenue.py add <stream> <ref> <amount> <ccy> "<what>"        expected or invoiced income
  py -I revenue.py settle <ref> <net_usd> "<evidence>" [YYYY-MM-DD]  money actually arrived, net of fees
  py -I revenue.py report [YYYY-MM]                                  month vs target, per stream, gap, pace
  py -I revenue.py line                                              one line for the session-start hook

Rules held here in code, not in a prompt:
  - Only SETTLED rows count toward the target, and settling needs evidence (a payout id, a bank or
    Payoneer/Deel reference, a file path). Invoiced and expected money is shown, never counted.
  - The USD figure at settlement is entered from the evidence (what actually landed). This tool
    never converts currency itself: inventing an FX rate would be inventing money.
  - Decimal throughout; rounding only when printed.
  - `ref` is an internal id (e.g. INV-2026-012). No client names: they are under NDA.
Target: USD 2,000 settled net a month minimum, no cap (set TARGET_USD for your own floor).
Ledger: ~/.claude/revenue/ledger.csv (local only, never mirrored to a repo).
"""
from __future__ import annotations

import calendar
import csv
import datetime as dt
import pathlib
import sys
from decimal import Decimal, InvalidOperation

TARGET_USD = Decimal("2000")
LEDGER = pathlib.Path.home() / ".claude" / "revenue" / "ledger.csv"
COLS = ["ref", "stream", "added", "amount", "ccy", "what", "status", "settled_on", "net_usd", "evidence"]
STREAMS = ("business", "personal")


def rows() -> list[dict]:
    if not LEDGER.exists():
        return []
    with LEDGER.open(encoding="utf-8", newline="") as f:
        return list(csv.DictReader(f))


def write(rs: list[dict]) -> None:
    LEDGER.parent.mkdir(parents=True, exist_ok=True)
    tmp = LEDGER.with_suffix(".tmp")
    with tmp.open("w", encoding="utf-8", newline="") as f:
        w = csv.DictWriter(f, COLS); w.writeheader(); w.writerows(rs)
    tmp.replace(LEDGER)


def money(s: str) -> Decimal:
    try:
        d = Decimal(s.replace(",", ""))
    except InvalidOperation:
        sys.exit(f"revenue: '{s}' is not an amount")
    if d <= 0:
        sys.exit("revenue: amount must be positive")
    return d


def add(stream: str, ref: str, amount: str, ccy: str, what: str) -> None:
    if stream not in STREAMS:
        sys.exit(f"revenue: stream must be one of {STREAMS}")
    rs = rows()
    if any(r["ref"] == ref for r in rs):
        sys.exit(f"revenue: ref {ref} exists")
    rs.append({"ref": ref, "stream": stream, "added": dt.date.today().isoformat(), "amount": str(money(amount)),
               "ccy": ccy.upper(), "what": what, "status": "invoiced", "settled_on": "", "net_usd": "", "evidence": ""})
    write(rs); print(f"added {ref}: {money(amount)} {ccy.upper()} ({stream}), invoiced - not counted until settled")


def settle(ref: str, net_usd: str, evidence: str, on: str | None = None) -> None:
    if len(evidence.strip()) < 6:
        sys.exit("revenue: settling needs real evidence (payout id, bank/Payoneer/Deel reference or file path)")
    rs = rows()
    r = next((r for r in rs if r["ref"] == ref), None)
    if r is None:
        sys.exit(f"revenue: no ref {ref}; add it first")
    if r["status"] == "settled":
        sys.exit(f"revenue: {ref} already settled on {r['settled_on']}")
    d = dt.date.fromisoformat(on) if on else dt.date.today()
    r.update(status="settled", settled_on=d.isoformat(), net_usd=str(money(net_usd)), evidence=evidence)
    write(rs); print(f"settled {ref}: USD {money(net_usd):,.2f} net on {d}")


def month_figures(ym: str) -> dict:
    rs = rows()
    settled = [r for r in rs if r["status"] == "settled" and r["settled_on"].startswith(ym)]
    by = {s: sum((Decimal(r["net_usd"]) for r in settled if r["stream"] == s), Decimal(0)) for s in STREAMS}
    open_ = [r for r in rs if r["status"] != "settled"]
    return {"settled": sum(by.values(), Decimal(0)), "by": by, "open": open_}


def report(ym: str | None = None) -> None:
    today = dt.date.today()
    ym = ym or today.strftime("%Y-%m")
    y, m = map(int, ym.split("-"))
    last = dt.date(y, m, calendar.monthrange(y, m)[1])
    f = month_figures(ym)
    gap = max(TARGET_USD - f["settled"], Decimal(0))
    days_left = (last - today).days + 1 if today <= last else 0
    print(f"Revenue {ym} (USD, settled net, actual, cash basis): {f['settled']:,.2f} of {TARGET_USD:,.0f} minimum target")
    for s, v in f["by"].items():
        print(f"  {s:9s} {v:12,.2f}")
    print(f"  gap to minimum: {gap:,.2f}" + (f"; {days_left} days left -> {gap / days_left:,.2f}/day needed" if gap and days_left else ""))
    if f["open"]:
        print(f"  not counted (invoiced/expected, any currency): {len(f['open'])} item(s)")
        for r in f["open"]:
            print(f"    {r['ref']:14s} {r['stream']:9s} {Decimal(r['amount']):12,.2f} {r['ccy']}  {r['what'][:50]}")
    else:
        print("  nothing invoiced or expected is recorded")


def line() -> None:
    today = dt.date.today(); ym = today.strftime("%Y-%m")
    f = month_figures(ym)
    last = dt.date(today.year, today.month, calendar.monthrange(today.year, today.month)[1])
    gap = max(TARGET_USD - f["settled"], Decimal(0))
    print(f"Revenue {ym}: USD {f['settled']:,.0f} settled of {TARGET_USD:,.0f} minimum (gap {gap:,.0f}, "
          f"{(last - today).days + 1} days left, {len(f['open'])} invoiced not yet paid). "
          "Money in: record it with ~/.claude/bin/revenue.py settle.")


if __name__ == "__main__":
    a = sys.argv[1:]
    cmds = {"add": lambda: add(*a[1:6]), "settle": lambda: settle(*a[1:5]), "report": lambda: report(*a[1:2]), "line": line}
    if not a or a[0] not in cmds:
        sys.exit(__doc__)
    cmds[a[0]]()

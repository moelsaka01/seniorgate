"""Drive the fresh held-out Sonnet/Haiku evaluation in passes, with a spend cap per usage window (not part of the harness).

  python tools/fresh_driver.py --model sonnet --runs 5 --budget-usd 7.5 [--start-at 05:20]

Pass k (k = 1..runs) runs conditions F,C,D,A with `--runs k`; finished rows are skipped, so passes resume. The usage
window cannot be read from a script, so spend is estimated from the rows' list cost: calibrated in this project at about
8.5 percentage points of the 5-hour window per list dollar. The driver writes bench/STOP when the list cost recorded since
it started reaches --budget-usd (7.5 USD is about 64%, leaving room for the runs in flight and my own session use).
"""
import argparse
import datetime
import glob
import json
import pathlib
import subprocess
import sys
import time

ROOT = pathlib.Path(__file__).resolve().parents[1]
RES = ROOT / "bench" / "results"
STOP = ROOT / "bench" / "STOP"


def spent(model, tag):
    t = 0.0
    for f in glob.glob(str(RES / f"[FCDA]_{tag}_{model}_s*.jsonl")):
        for l in open(f, encoding="utf-8"):
            if l.strip():
                c = json.loads(l).get("cost_usd_list") or 0
                t += sum(c) if isinstance(c, list) else c
    return t


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--model", required=True)
    ap.add_argument("--runs", type=int, default=5)
    ap.add_argument("--budget-usd", type=float, required=True)
    ap.add_argument("--start-at", default="")
    ap.add_argument("--tag", default="fresh")
    ap.add_argument("--auto-restart", action="store_true", help="after a spend cap, wait for the window reset and continue")
    ap.add_argument("--window-reset", default="", help="HH:MM (this machine's clock) at which the current usage window resets")
    a = ap.parse_args()
    if a.start_at:
        h, m = map(int, a.start_at.split(":"))
        while True:
            now = datetime.datetime.now()
            if (now.hour, now.minute) >= (h, m) and now.hour < h + 3:
                break
            time.sleep(20)
    window_end = None
    if a.window_reset:
        h, m = map(int, a.window_reset.split(":"))
        now = datetime.datetime.now()
        window_end = now.replace(hour=h, minute=m, second=0, microsecond=0)
        if window_end < now:
            window_end += datetime.timedelta(days=1)
    k = 1
    while k <= a.runs:
        if STOP.exists():
            STOP.unlink()
        base = spent(a.model, a.tag)
        print(f"window start {datetime.datetime.now():%m-%d %H:%M} recorded ${base:.2f}, budget ${a.budget_usd} more, pass {k}", flush=True)
        capped = False
        while k <= a.runs and not capped:
            p = subprocess.Popen([sys.executable, "tools/orchestrate.py", "--split", "fresh", "--model", a.model,
                                  "--conditions", "F,C,D,A", "--workers", "4", "--runs", str(k), "--tag", a.tag],
                                 cwd=ROOT, stdout=open(RES / f"orch_{a.tag}_{a.model}.log", "a"), stderr=subprocess.STDOUT)
            while p.poll() is None:
                if spent(a.model, a.tag) - base >= a.budget_usd and not STOP.exists():
                    STOP.write_text("fresh_driver: spend cap for this usage window")
                    print(f"cap reached in pass {k}: ${spent(a.model, a.tag) - base:.2f}", flush=True)
                time.sleep(15)
            if STOP.exists():
                capped = True
            else:
                print(f"pass {k} done, +${spent(a.model, a.tag) - base:.2f}", flush=True)
                k += 1
        if k > a.runs:
            break
        if not a.auto_restart:
            break
        if window_end is None or window_end < datetime.datetime.now():
            window_end = datetime.datetime.now() + datetime.timedelta(hours=5)
        wake = window_end + datetime.timedelta(minutes=2)
        print(f"waiting for the usage reset until {wake:%m-%d %H:%M}", flush=True)
        while datetime.datetime.now() < wake:
            time.sleep(30)
        window_end = datetime.datetime.now() + datetime.timedelta(hours=5)  # the new window starts with the next call
    print("driver finished" + (" (all passes done)" if k > a.runs else " (STOP present)"), flush=True)


if __name__ == "__main__":
    main()

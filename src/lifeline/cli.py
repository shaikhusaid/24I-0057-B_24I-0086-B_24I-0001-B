import argparse
import os
import time

import json

from .campaign import run_campaign
from .loader import Store, build_store
from .report_text import campaign_lines

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
DB = os.path.join(ROOT, "data", "master.sqlite")
MASTER = os.path.join(ROOT, "data", "master")
SEED = 4
# our seed-4 samples (Section 4.3): one per tier S, M, L and three trap cases
CAMPAIGN_CASES = ["1-04", "1-24", "1-44", "6-48", "8-47", "2-46"]


def cmd_setup(a):
    t0 = time.time()
    print(f"Reading the master dataset from {a.master}")
    build_store(a.master, DB)
    print(f"Wrote {os.path.relpath(DB, ROOT)} ({time.time() - t0:.0f}s)")


def store():
    return Store(DB)


def cmd_campaign(a):
    st = store()
    ids = a.case or CAMPAIGN_CASES
    for cid in ids:
        res = run_campaign(st.load(cid))
        text = "\n".join(campaign_lines(res))
        if getattr(a, "quiet", False):
            t = res["total"]
            print(f"  {cid}: {t['trips']} of 7 trips, {t['problems']} problems found by the checks")
        else:
            print(text)
            print()
        if a.save:
            out = os.path.join(ROOT, "results", "campaign")
            os.makedirs(out, exist_ok=True)
            with open(os.path.join(out, f"campaign_{cid}.txt"), "w", newline="\n") as f:
                f.write(f"Master dataset: {st.version}\n\n" + text + "\n")
            with open(os.path.join(out, f"campaign_{cid}.json"), "w", newline="\n") as f:
                json.dump(res, f, indent=1)


def cmd_experiments(a):
    from .experiments import hardware, run_round
    rounds = [a.round] if a.round else [1, 2, 3]
    print("\n".join(hardware()))
    print()
    for r in rounds:
        print(f"Experiment round {r}")
        run_round(DB, a.out, r, quick=a.quick)


def cmd_analyse(a):
    from .analysis import analyse
    analyse(a.out)


def cmd_ui(a):
    from .ui.server import serve
    serve(DB, os.path.join(ROOT, "results"), CAMPAIGN_CASES, SEED, port=a.port, open_browser=not a.no_browser)


def cmd_all(a):
    import subprocess
    import sys
    if not os.path.exists(DB):
        if not os.path.exists(os.path.join(a.master, "cases.csv")):
            raise SystemExit(f"The master dataset is not in {a.master}. Download it (see data/MASTER_DATASET.txt), "
                             "unzip it there and run again.")
        cmd_setup(a)
    steps = [
        ("Unit, integration and reference tests", [sys.executable, "-m", "unittest", "discover", "-s", "tests", "-t", "tests"]),
        ("Fault-injection tests", [sys.executable, os.path.join("tests", "fault_injection.py")]),
    ]
    for title, cmd in steps:
        print(f"\n{title}")
        r = subprocess.run(cmd, cwd=ROOT, capture_output=True, text=True)
        lines = [x for x in (r.stdout + r.stderr).strip().splitlines() if x.strip()]
        keep = [x for x in lines if x.startswith(("Ran ", "OK", "FAILED", "Summary:"))]
        print("\n".join(keep or lines[-2:]))
    print("\nSeven-day campaign on our six cases (results/campaign/)")
    cmd_campaign(argparse.Namespace(case=None, save=True, quiet=True))
    print()
    cmd_experiments(argparse.Namespace(round=None, quick=a.quick, out=os.path.join(ROOT, "results")))
    print()
    cmd_analyse(argparse.Namespace(out=os.path.join(ROOT, "results")))


def main(argv=None):
    ap = argparse.ArgumentParser(prog="main.py")
    sub = ap.add_subparsers(dest="cmd", required=True)
    p = sub.add_parser("setup", help="check the master dataset and build data/master.sqlite")
    p.add_argument("--master", default=MASTER)
    p.set_defaults(fn=cmd_setup)
    p = sub.add_parser("campaign", help="play the seven-day campaign")
    p.add_argument("--case", nargs="*", help="case ids (default: our six campaign cases)")
    p.add_argument("--save", action="store_true", help="write results/campaign/*.txt and *.json")
    p.set_defaults(fn=cmd_campaign)
    p = sub.add_parser("experiments", help="run the timing experiments (results/results.csv)")
    p.add_argument("--round", type=int, choices=[1, 2, 3], help="one round only (default: all)")
    p.add_argument("--quick", action="store_true", help="smallest sizes and one run only, for a quick check")
    p.add_argument("--out", default=os.path.join(ROOT, "results"))
    p.set_defaults(fn=cmd_experiments)
    p = sub.add_parser("analyse", help="growth fits, comparison table and plots from results.csv")
    p.add_argument("--out", default=os.path.join(ROOT, "results"))
    p.set_defaults(fn=cmd_analyse)
    p = sub.add_parser("ui", help="start the web interface in the browser")
    p.add_argument("--port", type=int, default=8765)
    p.add_argument("--no-browser", action="store_true")
    p.set_defaults(fn=cmd_ui)
    p = sub.add_parser("all", help="run everything from the master dataset: tests, campaign, experiments, analysis")
    p.add_argument("--master", default=MASTER)
    p.add_argument("--quick", action="store_true", help="small experiment sizes only")
    p.set_defaults(fn=cmd_all)
    a = ap.parse_args(argv)
    a.fn(a)

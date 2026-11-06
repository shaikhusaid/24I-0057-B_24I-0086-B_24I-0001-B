import argparse
import io
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(HERE))
from validate import validate


def run(path, subset):
    buf = io.StringIO()
    ok, problems = validate(path, subset, out=lambda s="": buf.write(s + "\n"))
    return ok, problems, buf.getvalue()


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--cases", default="cases.xlsx")
    ap.add_argument("--out", default="validation_report.txt")
    a = ap.parse_args()
    manifest = json.load(open(os.path.join(HERE, "manifest.json")))

    rep = []
    w = rep.append
    w("LIFELINE validation report")
    w("")
    w("1. cases.xlsx")
    w("")
    ok, _, text = run(a.cases, False)
    w(text.rstrip())
    w("")
    w("2. Test copies in validator/tests/")
    w("")
    w("Each file holds one case. A valid copy must pass. A broken copy has one defect")
    w("and must be rejected by the check named.")

    n_valid = n_valid_ok = n_broken = n_broken_ok = 0
    for m in manifest:
        good, problems, _ = run(os.path.join(HERE, m["file"]), True)
        rules = sorted({r for r, _ in problems})
        w("")
        w(f"{m['file']} (case {m['case']})")
        if m["expect"] == "PASS":
            n_valid += 1
            n_valid_ok += good
            w("Defect: none (valid copy)")
            w("Expected: PASS")
            w(f"Result: {'PASS' if good else 'FAIL'}")
        else:
            n_broken += 1
            caught = (not good) and m["rule"] in rules
            n_broken_ok += caught
            w(f"Defect: {m['defect'][0].upper()}{m['defect'][1:]}")
            w(f"Expected: rejected by {m['rule']}")
            w(f"Result: rejected by {', '.join(rules)}" if not good else "Result: not rejected")
        for r, msg in problems:
            w(f"  {r}: {msg}")

    all_good = ok and n_valid_ok == n_valid and n_broken_ok == n_broken
    summary = (f"{n_valid_ok} of {n_valid} valid copies pass, {n_broken_ok} of {n_broken} "
               f"broken copies rejected by the expected check")
    w("")
    w(f"Summary: cases.xlsx {'passes' if ok else 'FAILS'}; {summary}.")
    with open(a.out, "w", newline="\n") as f:
        f.write("\n".join(rep) + "\n")
    print(f"Wrote {a.out}")
    print(f"cases.xlsx {'passes' if ok else 'FAILS'}; {summary}.")
    sys.exit(0 if all_good else 1)


if __name__ == "__main__":
    main()

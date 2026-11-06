import argparse
import hashlib
import os
import sys
import zipfile

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from lifeline_val.loader import load, group_by_case
from lifeline_val.case import Case
from lifeline_val.checks_v1_v2 import v1, v2
from lifeline_val.checks_v3_v4 import v3, v4
from lifeline_val.checks_v5_v6 import v5, v6
from lifeline_val.checks_v7_v8 import v7, v8, variety

CHECKS = [("V2", v2), ("V3", v3), ("V4", v4), ("V5", v5), ("V6", v6), ("V7", v7), ("V8", v8)]
SCEN = {1: "Delta Flood", 2: "Mountain Earthquake", 3: "Coastal Cyclone",
        4: "Urban Flash Flood", 5: "Landslide Corridor", 6: "Outbreak Camp"}


# same hash as the generator prints: what is inside the xlsx, same on every PC
def content_sha(path):
    h = hashlib.sha256()
    try:
        with zipfile.ZipFile(path) as z:
            for name in sorted(z.namelist()):
                h.update(name.encode())
                h.update(z.read(name))
    except zipfile.BadZipFile:
        return "not a zip file"
    return h.hexdigest()


# subset=True checks only the cases present (used for the test copies)
def validate(path, subset=False, out=print):
    out(f"File: {os.path.basename(path)}")
    out(f"Content SHA-256: {content_sha(path)}")
    out("")
    wb = load(path)
    problems = list(wb.issues)
    for r, m in wb.issues:
        out(f"{r} FAIL: {m}")
    if not wb.issues:
        out("Sheets and headers: OK")

    groups = group_by_case(wb)
    cases_ids = [r[0] for r in wb.rows.get("cases", [])]
    for o in sorted(set(groups) - set(cases_ids)):
        problems.append(("V3", f"case_id {o} is in the data sheets but not in sheet cases"))
        out(f"V3 FAIL: case_id {o} is in the data sheets but not in sheet cases")
    seeds = sorted({r[1] for r in wb.rows.get("cases", []) if len(r) > 1})
    seed = seeds[0] if len(seeds) == 1 else None
    if len(seeds) > 1:
        problems.append(("V1", f"more than one group_seed: {seeds}"))
        out(f"V1 FAIL: more than one group_seed: {seeds}")
    if not subset:
        ks = sorted(int(c.split("-")[1]) for c in cases_ids if "-" in str(c) and str(c).split("-")[1].isdigit())
        if len(cases_ids) != 50 or len(set(cases_ids)) != 50 or ks != list(range(50)):
            msg = f"need exactly 50 different cases 00 to 49, found {len(set(cases_ids))}"
            problems.append(("V1", msg))
            out(f"V1 FAIL: {msg}")
        else:
            out(f"Case ids: {cases_ids[0]} to {cases_ids[-1]}, group seed {seed}: OK")
    out("")

    cases = []
    n_pass = 0
    for cid in dict.fromkeys(cases_ids):
        cid_s = cid if isinstance(cid, str) else str(cid)
        c = Case(cid_s, groups[cid_s]) if cid_s in groups else None
        E = list(wb.cell_issues.get(cid_s, []))
        if c is None:
            E.append(("V1", "case has no rows"))
        else:
            cases.append(c)
            try:
                v1(c, E, seed)
            except Exception as e:
                E.append(("V1", f"not checked, malformed data ({type(e).__name__}: {e})"))
            if c.k is not None and c.k <= 49 and c.info:
                for rule, fn in CHECKS:
                    try:
                        fn(c, E)
                    except Exception as e:
                        E.append((rule, f"not checked, malformed data ({type(e).__name__}: {e})"))
        label = f"{cid_s} (tier {c.tier}, {SCEN.get(c.scen, '')})" if c else cid_s
        if E:
            out(f"{label}: FAIL")
            for r, m in E:
                out(f"  {r}: {m}")
            problems += E
        else:
            n_pass += 1
            out(f"{label}: PASS")

    if not subset:
        out("")
        out("Variety rules (V7):")
        lines = []
        try:
            vp = variety(cases, lines)
        except Exception as e:
            vp = [("V7", f"variety rules not checked ({e})")]
        for ln in lines:
            out(ln)
        for r, m in vp:
            out(f"V7 FAIL: {m}")
        problems += vp

    out("")
    total = len(set(cases_ids))
    out(f"Result: {'PASS' if not problems else 'FAIL'}, {n_pass} of {total} cases pass")
    return not problems, problems


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("workbook")
    ap.add_argument("--subset", action="store_true",
                    help="validate only the cases present (test copies)")
    a = ap.parse_args()
    ok, _ = validate(a.workbook, a.subset)
    sys.exit(0 if ok else 1)


if __name__ == "__main__":
    main()

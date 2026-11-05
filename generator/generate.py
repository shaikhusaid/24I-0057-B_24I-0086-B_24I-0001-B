import argparse
import hashlib
import os
import sys
import time
import zipfile

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from lifeline_gen.assemble import SHEETS, build_case
from lifeline_gen.common import tier_of, scenario_of, SCENARIO_NAMES
from lifeline_gen import writer


# hash of what is inside the xlsx, same on Windows and Linux
def content_sha(path):
    h = hashlib.sha256()
    with zipfile.ZipFile(path) as z:
        for name in sorted(z.namelist()):
            h.update(name.encode())
            h.update(z.read(name))
    return h.hexdigest()


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--seed", type=int, required=True, help="group number")
    ap.add_argument("--out", default="cases.xlsx")
    ap.add_argument("--quiet", action="store_true")
    args = ap.parse_args()
    if args.seed < 1:
        ap.error("the group seed is the (positive) group number")

    t0 = time.time()
    all_rows = {name: [] for name, _ in SHEETS}
    for k in range(50):
        rows = build_case(args.seed, k)
        for name in all_rows:
            all_rows[name].extend(rows[name])
        if not args.quiet:
            print(f"Case {args.seed}-{k:02d} (tier {tier_of(k)}, {SCENARIO_NAMES[scenario_of(k)]})", flush=True)
    writer.write(all_rows, args.out)
    sha = content_sha(args.out)
    print(f"Wrote {args.out} ({os.path.getsize(args.out):,} bytes, {time.time() - t0:.0f}s)")
    print(f"Content SHA-256: {sha}")


if __name__ == "__main__":
    main()

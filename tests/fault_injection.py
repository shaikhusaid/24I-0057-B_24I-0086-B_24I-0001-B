import os
import re
import shutil
import subprocess
import sys
import tempfile

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))

# (name, file in src/lifeline, original text, faulty text)
FAULTS = [
    ("wrong boundary: a crate exactly as heavy as the capacity is never loaded",
     "inventory.py", "        if w > cap:\n            keep.append(None)", "        if w >= cap:\n            keep.append(None)"),
    ("wrong tie rule: among equal priorities the later alarm is released first",
     "alarms.py", "    return (-a[2], a[1], a[0])", "    return (-a[2], -a[1], a[0])"),
    ("wrong boundary: touching windows are treated as overlapping",
     "scheduling.py", "        if last is None or w[1] >= last:", "        if last is None or w[1] > last:"),
    ("missing check: blocked roads stay on today's map",
     "routes.py", "        if road_no in blocked:\n            continue\n", ""),
    ("missing validation check: an overweight load is not reported",
     "validation.py", '    if w > cap:\n        p.append(f"load weighs {w} kg, capacity is {cap} kg")\n', ""),
    ("union-find never detects a cycle",
     "cable.py", "        if ra == rb:\n            return False\n", ""),
]


def run_suite(src):
    env = dict(os.environ, LIFELINE_SRC=src)
    p = subprocess.run([sys.executable, "-m", "unittest", "discover", "-s", "tests", "-t", "tests"],
                       cwd=ROOT, env=env, capture_output=True, text=True)
    last = p.stderr.strip().splitlines()[-1] if p.stderr.strip() else ""
    ran = re.search(r"Ran (\d+) test", p.stderr)
    failed = re.findall(r"^(FAIL|ERROR): (\S+)", p.stderr, re.M)
    return p.returncode == 0, int(ran.group(1)) if ran else 0, last, failed


def main():
    out = []
    w = out.append
    w("Fault-injection tests")
    w("")
    w("Each fault is planted in a temporary copy of src/ and the whole test suite is run against it.")
    w("The suite must fail for every fault.")
    w("")
    ok, ran, last, _ = run_suite(os.path.join(ROOT, "src"))
    w(f"Without faults: {ran} tests, result {last}")
    caught = 0
    for name, fname, old, new in FAULTS:
        tmp = tempfile.mkdtemp()
        try:
            shutil.copytree(os.path.join(ROOT, "src"), os.path.join(tmp, "src"))
            path = os.path.join(tmp, "src", "lifeline", fname)
            text = open(path).read()
            if text.count(old) != 1:
                w("")
                w(f"Fault: {name}")
                w(f"  could not plant it: the original text was not found exactly once in {fname}")
                continue
            with open(path, "w") as f:
                f.write(text.replace(old, new))
            ok, ran, last, failed = run_suite(os.path.join(tmp, "src"))
        finally:
            shutil.rmtree(tmp)
        caught += not ok
        w("")
        w(f"Fault: {name} ({fname})")
        w(f"  Result: {last}" + ("" if not ok else "  <- NOT CAUGHT"))
        counts = {}
        for kind, test in failed:
            counts[(kind, test)] = counts.get((kind, test), 0) + 1
        for (kind, test), n in counts.items():
            w(f"  {kind}: {test}" + (f" ({n} sub-cases)" if n > 1 else ""))
    w("")
    w(f"Summary: {caught} of {len(FAULTS)} faults caught by the test suite.")
    text = "\n".join(out) + "\n"
    print(text)
    os.makedirs(os.path.join(ROOT, "results"), exist_ok=True)
    with open(os.path.join(ROOT, "results", "fault_injection.txt"), "w", newline="\n") as f:
        f.write(text)
    sys.exit(0 if caught == len(FAULTS) else 1)


if __name__ == "__main__":
    main()

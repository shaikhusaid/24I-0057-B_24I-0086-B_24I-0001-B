import os
import sys
import unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
# LIFELINE_SRC lets the fault-injection runner test a changed copy of src/
sys.path.insert(0, os.environ.get("LIFELINE_SRC", os.path.join(ROOT, "src")))
DB = os.path.join(ROOT, "data", "master.sqlite")

_store = None


def store():
    global _store
    if not os.path.exists(DB):
        raise unittest.SkipTest("data/master.sqlite missing: run  python main.py setup  first")
    if _store is None:
        from lifeline.loader import Store
        _store = Store(DB)
    return _store

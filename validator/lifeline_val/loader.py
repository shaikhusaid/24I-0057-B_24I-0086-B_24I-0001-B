import hashlib
import re
import zipfile

from openpyxl import load_workbook

from .spec import SHEETS, SHEET_NAMES, HEADERS, TEXT_COLUMNS

MAX_REPORT = 8


class Workbook:
    def __init__(self):
        self.rows = {}
        self.issues = []
        self.cell_issues = {}
        self.content_digest = ""


# formulas and merged cells are only visible in the raw sheet XML
def _scan_xml(path, issues):
    with zipfile.ZipFile(path) as z:
        for name in z.namelist():
            if not name.startswith("xl/worksheets/sheet"):
                continue
            data = z.read(name)
            if b"<mergeCell " in data or b"<mergeCells" in data:
                issues.append(("V1", f"merged cells found in {name}"))
            if re.search(rb"<f[ >]", data):
                issues.append(("V1", f"formula cells found in {name}"))


def load(path):
    wb = Workbook()
    try:
        _scan_xml(path, wb.issues)
    except zipfile.BadZipFile:
        wb.issues.append(("V1", "file is not an .xlsx workbook"))
        return wb
    x = load_workbook(path, read_only=True, data_only=False)
    names = x.sheetnames
    if names != SHEET_NAMES:
        extra = [n for n in names if n not in SHEET_NAMES]
        missing = [n for n in SHEET_NAMES if n not in names]
        msg = "sheets are not exactly the 20 required sheets in order"
        if extra:
            msg += f"; extra: {extra}"
        if missing:
            msg += f"; missing: {missing}"
        wb.issues.append(("V1", msg))
    digest = hashlib.sha256()
    for name, header in SHEETS:
        if name not in names:
            wb.rows[name] = []
            continue
        ws = x[name]
        it = ws.iter_rows(values_only=True)
        try:
            got = list(next(it))
        except StopIteration:
            got = []
        while got and got[-1] is None:
            got.pop()
        if got != header:
            wb.issues.append(("V1", f"sheet {name}: header {got} != {header}"))
        types = ["str" if col in TEXT_COLUMNS else "int" for col in header]
        rows, prev = [], None
        counts = {}
        for rno, r in enumerate(it, start=2):
            r = list(r)
            while len(r) > len(header) and r[-1] is None:
                r.pop()
            if all(v is None for v in r):
                wb.issues.append(("V1", f"sheet {name}: empty row {rno}"))
                continue
            if len(r) != len(header):
                wb.issues.append(("V1", f"sheet {name}: row {rno} has {len(r)} cells, expected {len(header)}"))
                continue
            cid = r[0] if isinstance(r[0], str) else str(r[0])
            for col, want, v in zip(header, types, r):
                ok = (type(v) is int) if want == "int" else isinstance(v, str)
                if ok and want == "str" and not all(32 <= ord(ch) < 127 for ch in v):
                    ok = False
                if not ok:
                    lst = wb.cell_issues.setdefault(cid, [])
                    key = (name, col)
                    counts[key] = counts.get(key, 0) + 1
                    if counts[key] <= MAX_REPORT:
                        lst.append(("V1", f"sheet {name} row {rno}: {col}={v!r} is not "
                                          f"{'an integer' if want == 'int' else 'ASCII text'}"))
            key = (cid, r[1])
            try:
                if prev is not None and key < prev:
                    wb.cell_issues.setdefault(cid, []).append(
                        ("V1", f"sheet {name} row {rno}: rows not sorted by case_id, then {header[1]}"))
            except TypeError:
                wb.cell_issues.setdefault(cid, []).append(
                    ("V1", f"sheet {name} row {rno}: cannot sort ({header[1]} has mixed types)"))
            prev = key
            rows.append(tuple(r))
            digest.update(repr((name, tuple(r))).encode())
        wb.rows[name] = rows
    x.close()
    wb.content_digest = digest.hexdigest()
    return wb


def group_by_case(wb):
    by = {}
    for name in SHEET_NAMES:
        for r in wb.rows.get(name, []):
            cid = r[0] if isinstance(r[0], str) else str(r[0])
            by.setdefault(cid, {n: [] for n in SHEET_NAMES})[name].append(r[1:])
    return by

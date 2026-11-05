import datetime
import os
import re
import zipfile

# lxml off so every PC writes exactly the same bytes
os.environ["OPENPYXL_LXML"] = "False"
from openpyxl import Workbook

from .assemble import SHEETS

FIXED = datetime.datetime(2026, 1, 1, 0, 0, 0)


def write(all_rows, path):
    wb = Workbook(write_only=True)
    wb.properties.creator = "LIFELINE generator"
    wb.properties.created = FIXED
    for name, header in SHEETS:
        ws = wb.create_sheet(title=name)
        ws.append(header)
        for row in sorted(all_rows[name], key=_sort_key):
            ws.append(list(row))
    wb.save(path)
    normalise(path)


def _sort_key(row):
    return tuple(row)


# fixed timestamps so the same seed always gives the same file
def normalise(path):
    with zipfile.ZipFile(path) as z:
        items = [(i.filename, z.read(i.filename)) for i in z.infolist()]
    stamp = b"2026-01-01T00:00:00Z"
    with zipfile.ZipFile(path, "w", zipfile.ZIP_DEFLATED) as z:
        for name, data in items:
            if name == "docProps/core.xml":
                data = re.sub(rb"(<dcterms:(created|modified)[^>]*>)[^<]*(<)",
                              rb"\g<1>" + stamp + rb"\g<3>", data)
            info = zipfile.ZipInfo(name, date_time=(2026, 1, 1, 0, 0, 0))
            info.compress_type = zipfile.ZIP_DEFLATED
            info.external_attr = 0o644 << 16
            z.writestr(info, data)

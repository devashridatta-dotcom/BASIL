import zipfile
import xml.etree.ElementTree as ET
from pathlib import Path
from openpyxl import load_workbook

p = Path("reports/BASIL_Phase1_PR354_Test_Report.xlsx")
with zipfile.ZipFile(p) as z:
    assert z.testzip() is None
    for n in z.namelist():
        if n.endswith(".xml") or n.endswith(".rels"):
            ET.fromstring(z.read(n))
w = load_workbook(p, data_only=False)
d = load_workbook(p, data_only=True)
names = ["Overview", "Test Summary", "Workflow Jobs", "API Suites",
         "Browser Specs", "Acceptance Map", "PR and DCO", "Review CI",
         "Phase 2 and Limits", "Evidence Links"]
assert w.sheetnames == names, w.sheetnames
for s in w:
    assert s.freeze_panes == "A5", s.title
    assert s.auto_filter.ref, s.title
assert [d["Overview"][f"B{r}"].value for r in (12,13,14,15)] == [11,1346,123,27]
assert d["Overview"]["C18"].value == "ACTION REQUIRED"
assert d["Overview"]["C19"].value == "NOT ALL GREEN"
assert w["Overview"]["B13"].data_type == "f"
a = d["API Suites"]
assert a.max_row == 70
assert sum(a.cell(r,2).value for r in range(5,71)) == 1346
b = d["Browser Specs"]
assert b.max_row == 31
assert sum(b.cell(r,3).value for r in range(5,32)) == 123
assert sum(b.cell(r,4).value for r in range(5,32)) == 123
assert all(b.cell(r,c).value == 0 for r in range(5,32) for c in (5,6,7))
assert all(b.cell(r,8).value == "PASS" for r in range(5,32))
j = d["Workflow Jobs"]
assert j.max_row == 15
assert all(j.cell(r,2).value == "success" for r in range(5,16))
links = sum(bool(c.hyperlink) for s in w for row in s for c in row)
assert links > 100, links
values = "\n".join(str(c.value or "") for s in d for row in s for c in row)
assert "Signed-off-by" in values
assert "STARTUP FAILURE" in values
assert "2.0-dev" in values
assert "conditional" in values.lower()
print(f"Workbook verified: {len(w.sheetnames)} sheets, 66 API suites / 1346 passed, "
      f"27 browser files / 123 passed, {links} hyperlinks; "
      "DCO and current-run startup failure correctly flagged.")

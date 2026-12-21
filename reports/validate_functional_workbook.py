"""Validate the standalone functional test report."""
from pathlib import Path
import xml.etree.ElementTree as ET
import zipfile
from openpyxl import load_workbook

path = Path("reports/BASIL_Railway_Functional_Test_Report.xlsx")
with zipfile.ZipFile(path) as archive:
    assert archive.testzip() is None
    for name in archive.namelist():
        if name.endswith((".xml", ".rels")):
            ET.fromstring(archive.read(name))
book = load_workbook(path, data_only=True)
assert book.sheetnames == ["Test Overview", "Functional Steps", "Test Data", "Execution Evidence"]
for sheet in book:
    assert sheet.freeze_panes == "A5"
    assert sheet.auto_filter.ref
steps = book["Functional Steps"]
assert steps.max_row == 13
for row in range(5, 14):
    assert steps.cell(row, 1).value == row - 4
    assert all(steps.cell(row, col).value for col in range(2, 8))
    assert steps.cell(row, 5).value == "PASS"
    assert steps.cell(row, 6).hyperlink
    assert steps.cell(row, 7).hyperlink
overview = {row[0].value: row[1].value for row in book["Test Overview"].iter_rows(min_row=5)}
assert overview["Overall result"] == "PASS"
assert overview["Automated case count"] == 1
assert overview["Passed cases"] == 1
assert overview["Failed cases"] == 0
assert overview["Executed commit"] == "2461dafd902e111f51efcd681e63dd1f65cc18b1"
text = "\n".join(str(cell.value or "") for sheet in book for row in sheet for cell in row)
assert "1 passing (21s)" in text
assert "Screenshots: 0; Video: false" in text
assert "19610ms" in text
assert "No delete action was performed." in text
assert "not a new execution" in text
links = sum(bool(cell.hyperlink) for sheet in book for row in sheet for cell in row)
assert links >= 30
print(f"Verified functional report: 4 sheets, 9 documented steps, 1 passing automated case, "
      f"0 failures/skips and {links} evidence/source hyperlinks.")

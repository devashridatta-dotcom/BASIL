"""Validate the final testing workbook without modifying repository content."""
from pathlib import Path
import xml.etree.ElementTree as ET
import zipfile

from openpyxl import load_workbook

path = Path("reports/BASIL_Phase1_PR354_Test_Report.xlsx")
with zipfile.ZipFile(path) as archive:
    assert archive.testzip() is None
    for name in archive.namelist():
        if name.endswith((".xml", ".rels")):
            ET.fromstring(archive.read(name))
formulas = load_workbook(path, data_only=False)
values = load_workbook(path, data_only=True)
expected = ["Overview", "Test Summary", "Workflow Jobs", "API Suites",
            "Browser Specs", "Acceptance Map", "PR and DCO", "Review CI",
            "Phase 2 and Limits", "Evidence Links", "Database Startup", "API Coverage"]
assert formulas.sheetnames == expected
for sheet in formulas:
    assert sheet.freeze_panes == "A5", sheet.title
    assert sheet.auto_filter.ref, sheet.title
overview = values["Overview"]
assert [overview[f"B{row}"].value for row in (12, 13, 14, 15)] == [11, 1350, 123, 27]
assert overview["C18"].value == "ACTION REQUIRED"
assert overview["C19"].value == "PASS"
assert overview["C20"].value == "RESOLVED"
assert formulas["Overview"]["B13"].data_type == "f"
api = values["API Suites"]
assert api.max_row == 71
assert sum(api.cell(row, 2).value for row in range(5, 72)) == 1350
assert any(api.cell(row, 1).value == "api/test/test_database_initialization.py"
           and api.cell(row, 2).value == 4 for row in range(5, 72))
browser = values["Browser Specs"]
assert browser.max_row == 31
assert sum(browser.cell(row, 3).value for row in range(5, 32)) == 123
assert sum(browser.cell(row, 4).value for row in range(5, 32)) == 123
assert all(browser.cell(row, col).value == 0
           for row in range(5, 32) for col in (5, 6, 7))
assert all(browser.cell(row, 8).value == "PASS" for row in range(5, 32))
assert len({browser.cell(row, 1).value for row in range(5, 32)}) == 27
jobs = values["Workflow Jobs"]
assert jobs.max_row == 15
assert all(jobs.cell(row, 2).value == "success" for row in range(5, 16))
review = values["Review CI"]
assert all(review.cell(row, 3).value == "success" for row in range(5, 16))
startup = values["Database Startup"]
assert all(startup.cell(row, 3).value == "PASS" for row in range(5, 9))
coverage = values["API Coverage"]
assert coverage.cell(23, 1).value == "TOTAL"
assert coverage.cell(23, 6).value == 61
assert sum(coverage.cell(row, 2).value for row in range(5, 23)) == 13338
link_count = sum(bool(cell.hyperlink) for sheet in formulas for row in sheet for cell in row)
assert link_count > 100
text = "\n".join(str(cell.value or "") for sheet in values for row in sheet for cell in row)
assert "Signed-off-by" in text
assert "CONDITIONAL" in text
assert "2.0-dev" in text
assert "MANUAL UPDATE" in text
assert overview["B8"].value == "2461dafd902e111f51efcd681e63dd1f65cc18b1"
print(f"Verified {len(expected)} sheets, 1,350 API tests / 67 files, "
      f"123 browser tests / 27 files, all 11 workflow jobs, "
      f"four startup regression cases and {link_count} evidence hyperlinks.")
print("DCO remains action required. Historical startup failure is resolved; "
      "Phase 2 adapter remains conditional. PR description refresh is supplied separately.")

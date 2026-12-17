"""Creates sample documents (text PDFs, DOCX, XLSX) and the demo SQLite database.
Add a scanned PDF page to data/docs/ by hand to exercise the OCR fallback."""
import sqlite3
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
from config import DATA_DIR, DB_PATH  # noqa: E402

EMPLOYEES = [
    ("E1001", "Asha", "Engineering", 12.5),
    ("E1002", "Ravi", "HR", 8.0),
    ("E1003", "Meena", "Engineering", 10.0),
    ("E1004", "Karthik", "Finance", 15.0),
    ("E1005", "Divya", "Engineering", 6.5),
    ("E1006", "Arun", "Sales", 9.0),
    ("E1007", "Priya", "Marketing", 11.0),
    ("E1008", "Suresh", "Operations", 7.0),
]


def make_pdf(path, lines):
    from reportlab.pdfgen import canvas
    c = canvas.Canvas(str(path))
    y = 800
    for line in lines:
        c.drawString(72, y, line)
        y -= 22
    c.save()


def main():
    DATA_DIR.mkdir(parents=True, exist_ok=True)
    DB_PATH.parent.mkdir(parents=True, exist_ok=True)

    make_pdf(DATA_DIR / "policy_leave.pdf", [
        "Leave Policy 2026",
        "Annual leave accrues at 1.5 days per month of service.",
        "Unused leave may be carried forward up to a limit of 10 days into the next calendar year.",
        "Leave requests need at least 14 days notice to the line manager.",
        "The company observes 12 public holidays per year.",
    ])
    make_pdf(DATA_DIR / "hr_salary_policy.pdf", [
        "HR Confidential: Salary Policy",
        "Form HR-204: Salary Revision Request.",
        "Submit Form HR-204 to the HR team by 31 March each year.",
        "Salary revisions are approved by the HR director after the annual review.",
    ])

    import docx
    d = docx.Document()
    d.add_heading("Employee Handbook", 0)
    d.add_heading("Working Hours", 1)
    d.add_paragraph("Core hours are 10:00 to 16:00. Flexible start between 08:00 and 10:00.")
    d.add_heading("Remote Work", 1)
    d.add_paragraph("Remote work requires manager approval and is capped at 3 days a week.")
    d.add_heading("Code of Conduct", 1)
    d.add_paragraph("Report concerns to ethics@company.example within 5 working days.")
    d.save(DATA_DIR / "employee_handbook.docx")

    import openpyxl
    wb = openpyxl.Workbook()
    ws = wb.active
    ws.title = "Balances"
    ws.append(["emp_id", "name", "department", "annual_leave_balance"])
    for row in EMPLOYEES:
        ws.append(list(row))
    ws2 = wb.create_sheet("Requests")
    ws2.append(["emp_id", "from", "to", "type", "status"])
    ws2.append(["E1001", "2026-01-10", "2026-01-12", "annual", "approved"])
    ws2.append(["E1003", "2026-02-02", "2026-02-02", "sick", "approved"])
    ws2.append(["E1005", "2026-03-05", "2026-03-09", "annual", "pending"])
    wb.save(DATA_DIR / "leave_data.xlsx")

    conn = sqlite3.connect(DB_PATH)
    conn.executescript("""
        DROP TABLE IF EXISTS employees;
        DROP TABLE IF EXISTS leave_balances;
        CREATE TABLE employees (emp_id TEXT PRIMARY KEY, name TEXT, department TEXT);
        CREATE TABLE leave_balances (emp_id TEXT PRIMARY KEY, annual_leave_balance REAL);
    """)
    conn.executemany("INSERT INTO employees VALUES (?,?,?)", [(e[0], e[1], e[2]) for e in EMPLOYEES])
    conn.executemany("INSERT INTO leave_balances VALUES (?,?)", [(e[0], e[3]) for e in EMPLOYEES])
    conn.commit()
    conn.close()
    print(f"Sample data written to {DATA_DIR} and {DB_PATH}")


if __name__ == "__main__":
    main()

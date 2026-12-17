"""Safe SQL tools: parameterised templates, read-only connections, SELECT-only guard."""
import re
import sqlite3
from contextlib import closing

from config import DB_PATH

SELECT_ONLY = re.compile(r"^\s*select\b", re.I)


def _ro():
    # mode=ro: the database refuses any write at the connection level
    return sqlite3.connect(f"file:{DB_PATH}?mode=ro", uri=True)


def run_select(sql, params=()):
    if not SELECT_ONLY.match(sql):
        raise PermissionError("Only SELECT statements are allowed")
    with closing(_ro()) as conn:
        return conn.execute(sql, params).fetchall()


def get_leave_balance(emp_id: str) -> dict:
    rows = run_select(
        "SELECT emp_id, annual_leave_balance FROM leave_balances WHERE emp_id = ?", (emp_id,))
    return {"emp_id": emp_id, "balance": rows[0][1]} if rows else {"error": "not found"}


def count_employees(department: str) -> dict:
    rows = run_select("SELECT COUNT(*) FROM employees WHERE department = ?", (department,))
    return {"department": department, "count": rows[0][0]}

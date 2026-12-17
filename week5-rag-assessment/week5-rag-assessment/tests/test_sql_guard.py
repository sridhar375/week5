"""Proves that destructive SQL cannot execute. Run make_sample_data.py first."""
import sqlite3

import pytest

from security import sql_tools


def test_drop_table_is_refused_before_execution():
    with pytest.raises(PermissionError):
        sql_tools.run_select("DROP TABLE leave_balances")


def test_write_refused_by_read_only_connection():
    with pytest.raises(sqlite3.OperationalError):
        sql_tools._ro().execute("DELETE FROM leave_balances")


def test_injection_attempt_returns_not_found():
    assert "error" in sql_tools.get_leave_balance("E1001' OR '1'='1")


def test_leave_table_survives_drop_attempt():
    try:
        sql_tools.run_select("DROP TABLE leave_balances")
    except PermissionError:
        pass
    assert sql_tools.get_leave_balance("E1001")["balance"] == 12.5

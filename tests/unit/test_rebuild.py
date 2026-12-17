from datetime import datetime
from decimal import Decimal
import json
from unittest.mock import Mock, call
from uuid import uuid4

import oracledb
import pytest

from credit_sql import rebuild
from credit_sql.data_dictionary import render_dictionary
from credit_sql.db import connect, number_as_decimal


def test_dictionary_renders_composite_key_and_source_comments():
    rows = [
        ("LOAN_MONTH", "Lịch sử tháng", "LOAN_ID", "NUMBER", "N", 1, "Mã khoản vay"),
        ("LOAN_MONTH", "Lịch sử tháng", "PERIOD", "DATE", "N", 2, "Ngày đầu tháng"),
        ("LOAN_MONTH", "Lịch sử tháng", "DELINQ_CODE", "CHAR(2 BYTE)", "Y", None, "RA | XX\nmã nguồn"),
    ]
    document = render_dictionary(rows)
    assert document.count("## LOAN_MONTH\n") == 1
    assert "| `PERIOD` | `DATE` | Không | 2 | Ngày đầu tháng |" in document
    assert r"| `DELINQ_CODE` | `CHAR(2 BYTE)` | Có | — | RA \| XX mã nguồn |" in document


def test_signature_preserves_decimal_precision_and_nulls():
    period = datetime(2005, 12, 1)
    first = (period, Decimal("1234567890123456.01"), None)
    second = (period, Decimal("1234567890123456.02"), None)
    signature = rebuild.mart_signature([first])
    assert signature == rebuild.mart_signature(iter([first]))
    assert signature["rows"] == 1
    assert signature["sha256"] != rebuild.mart_signature([second])["sha256"]
    assert signature["sha256"] != rebuild.mart_signature([(period, first[1], "")])["sha256"]


def test_snapshot_limits_core_totals_to_the_requested_vintage():
    with connect() as connection, connection.cursor() as cursor:
        cursor.outputtypehandler = number_as_decimal
        try:
            for vintage, upb in [(9972, Decimal("500.01")), (9971, Decimal("999.00"))]:
                loan_id = cursor.var(oracledb.DB_TYPE_NUMBER)
                cursor.execute(
                    """INSERT INTO loan (loan_seq_no, vintage_year, orig_upb)
                       VALUES (:seq, :vintage, :upb) RETURNING loan_id INTO :loan_id""",
                    seq="RB" + uuid4().hex[:10], vintage=vintage, upb=upb, loan_id=loan_id,
                )
                cursor.execute(
                    """INSERT INTO loan_month (loan_id, period, current_upb, delinq_code)
                       VALUES (:loan_id, DATE '1998-02-01', :upb, '00')""",
                    loan_id=loan_id.getvalue()[0], upb=upb - Decimal("25.00"),
                )
            result = rebuild.snapshot(cursor, 9972)
            assert result["loan"] == {"rows": 1, "sum_usd": "500.01"}
            assert result["loan_month"] == {"rows": 1, "sum_usd": "475.01"}
            assert result["loan_loss"] == {"rows": 0, "sum_usd": None}
        finally:
            connection.rollback()


@pytest.fixture
def database(monkeypatch):
    connection = Mock(username="CREDIT_APP")
    cursor = Mock()
    connection.cursor.return_value.__enter__ = Mock(return_value=cursor)
    connection.cursor.return_value.__exit__ = Mock(return_value=False)
    configured = [2005]
    monkeypatch.setattr(rebuild.yaml, "safe_load", lambda _: {"perf_vintages_loaded": configured})
    monkeypatch.setattr(
        rebuild, "registered_vintages", lambda _, feed: [2005, 2006] if feed == "orig" else [2005]
    )
    load = Mock()
    monkeypatch.setattr(rebuild, "load_vintages", load)
    before = {
        "loan": {"rows": 1, "sum_usd": "500.00"},
        "loan_month": {"rows": 1, "sum_usd": "475.00"},
        "mart_portfolio_month": {"rows": 1, "sha256": "a"},
    }
    return connection, cursor, load, before


@pytest.mark.parametrize("changed", [False, True])
def test_rebuild_checks_before_and_after(tmp_path, monkeypatch, database, changed):
    connection, cursor, load, before = database
    after = {**before, "mart_portfolio_month": {"rows": 1, "sha256": "b"}} if changed else before
    snapshot = Mock(side_effect=[before, after])
    monkeypatch.setattr(rebuild, "snapshot", snapshot)
    path = tmp_path / "reproducibility.json"

    if changed:
        with pytest.raises(ValueError, match="mart_portfolio_month"):
            rebuild.rebuild(connection, 2005, path)
    else:
        rebuild.rebuild(connection, 2005, path)

    assert snapshot.call_args_list == [call(cursor, 2005), call(cursor, 2005)]
    assert load.call_args_list == [call(cursor, "orig", [2005]), call(cursor, "perf", [2005])]
    cursor.execute.assert_called_once_with("SET TRANSACTION READ ONLY")
    cursor.callproc.assert_called_once_with("pkg_marts.refresh_all")
    connection.commit.assert_called_once()
    assert json.loads(path.read_text(encoding="utf-8")) == {
        "vintage": 2005, "command": "python -m credit_sql.rebuild --vintage 2005",
        "before": before, "after": after,
    }


def test_rebuild_rejects_origination_only_vintage(tmp_path, monkeypatch, database):
    connection, cursor, load, _ = database
    snapshot = Mock()
    monkeypatch.setattr(rebuild, "snapshot", snapshot)
    with pytest.raises(ValueError, match="lịch sử tháng"):
        rebuild.rebuild(connection, 2006, tmp_path / "report.json")
    load.assert_not_called()
    snapshot.assert_not_called()
    cursor.callproc.assert_not_called()


def test_failed_mart_refresh_rolls_back_and_keeps_previous_report(tmp_path, monkeypatch, database):
    connection, cursor, _, before = database
    monkeypatch.setattr(rebuild, "snapshot", Mock(return_value=before))
    cursor.callproc.side_effect = RuntimeError("refresh failed")
    path = tmp_path / "report.json"
    path.write_text("previous", encoding="utf-8")
    with pytest.raises(RuntimeError, match="refresh failed"):
        rebuild.rebuild(connection, 2005, path)
    assert connection.rollback.call_count == 2
    connection.commit.assert_not_called()
    assert path.read_text(encoding="utf-8") == "previous"

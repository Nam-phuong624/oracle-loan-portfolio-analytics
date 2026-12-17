import pytest

from credit_sql.db import connect, split_sql
from credit_sql.perf import SQL_DIR, measure, validate_results


def test_measure_collects_actual_cursor_statistics_and_rows():
    with connect() as connection, connection.cursor() as cursor:
        measured = measure(
            cursor,
            "SELECT /*+ GATHER_PLAN_STATISTICS */ dummy FROM dual WHERE dummy = :value",
            {"value": "X"},
        )
    assert measured.rows == [("X",)]
    assert measured.buffer_gets > 0
    assert measured.elapsed_ms >= 0
    assert "Plan hash value" in measured.plan
    assert "A-Rows" in measured.plan
    assert "DUAL" in measured.objects


def test_monthly_d90_reo_uses_only_numeric_d90_and_reo_in_period():
    path = SQL_DIR / "q03_monthly_d90_reo.sql"
    (sql,) = split_sql(path.read_text(encoding="utf-8"))
    fixture = """
        WITH loan_month (period, delinq_code, current_upb) AS (
            SELECT DATE '2009-12-01', '03', 300 FROM dual UNION ALL
            SELECT DATE '2009-12-01', '06', 0 FROM dual UNION ALL
            SELECT DATE '2009-12-01', 'RA', 600 FROM dual UNION ALL
            SELECT DATE '2009-12-01', '02', 500 FROM dual UNION ALL
            SELECT DATE '2009-12-01', 'XX', 300 FROM dual UNION ALL
            SELECT DATE '2010-01-01', '04', 400 FROM dual
        )
    """
    with connect() as connection, connection.cursor() as cursor:
        cursor.execute(fixture + sql.replace(" PARTITION FOR (DATE '2009-12-01')", ""))
        assert cursor.fetchall() == [(3, 900)]


def test_result_comparison_accepts_different_order_and_preserves_nulls():
    validate_results("example", [(1,), (None,), (1,)], [(1,), (1,), (None,)])


@pytest.mark.parametrize(("before", "after"), [
    ([(1,), (1,)], [(1,)]),
    ([(1,)], [(2,)]),
    ([], []),
])
def test_result_comparison_rejects_missing_or_changed_rows(before, after):
    with pytest.raises(ValueError, match="example"):
        validate_results("example", before, after)

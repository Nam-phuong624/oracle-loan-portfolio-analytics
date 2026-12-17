import csv
import json
from datetime import datetime
from pathlib import Path
from tempfile import TemporaryDirectory

import pytest

from credit_sql.analytics import QUERY_DIR, export_reports
from credit_sql.db import connect


@pytest.fixture
def connection():
    with connect() as session:
        yield session


@pytest.fixture
def scratch_dir():
    with TemporaryDirectory(prefix="credit-analytics-test-") as directory:
        yield Path(directory)


def run_timeline(connection, filename, months, terminations=()):
    query = (QUERY_DIR / filename).read_text(encoding="utf-8").partition("\n")[2]
    assert query.startswith("WITH ")
    fixtures = """
        WITH loan_month AS (
            SELECT loan_id, TO_DATE(month_text, 'YYYY-MM-DD') AS period, 100 AS current_upb,
                   delinq_code, TO_NUMBER(delinq_code DEFAULT NULL ON CONVERSION ERROR) AS delinq_months,
                   mod_flag, NULL AS payment_deferral_flag, NULL AS borrower_assistance_plan
            FROM JSON_TABLE(:months, '$[*]' COLUMNS (
                loan_id NUMBER PATH '$[0]', month_text VARCHAR2(10) PATH '$[1]',
                delinq_code VARCHAR2(2) PATH '$[2]', mod_flag VARCHAR2(1) PATH '$[3]'
            ))
        ), loan_termination AS (
            SELECT loan_id, zero_balance_code, TO_DATE(month_text, 'YYYY-MM-DD') AS zero_balance_date
            FROM JSON_TABLE(:terminations, '$[*]' COLUMNS (
                loan_id NUMBER PATH '$[0]', zero_balance_code VARCHAR2(2) PATH '$[1]',
                month_text VARCHAR2(10) PATH '$[2]'
            ))
        ),
    """
    with connection.cursor() as cursor:
        cursor.execute(fixtures + query.removeprefix("WITH "),
                       months=json.dumps(months), terminations=json.dumps(terminations))
        return cursor.fetchall()


def test_roll_rate_distinguishes_missing_unknown_and_termination(connection):
    rows = run_timeline(connection, "q01_roll_rate.sql", [
        (1, "2009-12-01", "00"), (1, "2010-01-01", "RA"),
        (2, "2009-12-01", "00"),
        (3, "2009-12-01", "00"), (3, "2010-01-01", "XX"),
        (4, "2009-12-01", "00"), (4, "2010-01-01", "00"),
        (5, "2009-12-01", "00"), (5, "2010-01-01", "00"),
        (6, "2009-12-01", "XX"), (6, "2010-01-01", "00"),
        (7, "2009-01-01", "00"), (7, "2009-03-01", "03"),
    ], [(4, "09", "2010-01-01"), (5, "01", "2009-12-01")])
    assert [(to_bucket, loans, rate) for period, source, to_bucket, loans, rate in rows
            if period == datetime(2009, 12, 1) and source == "CUR"] == [
        ("D120P", 1, 0.25), ("LOSS", 1, 0.25), ("NO_OBSERVATION", 1, 0.25), ("OTHER", 1, 0.25),
    ]
    assert rows[0] == (datetime(2009, 1, 1), "CUR", "NO_OBSERVATION", 1, 1)


def test_self_cures_require_known_adjacent_active_months_without_support(connection):
    rows = run_timeline(connection, "q02_self_cure.sql", [
        (1, "2008-12-01", "01"), (1, "2009-01-01", "00"),
        (2, "2008-12-01", "01"), (2, "2009-01-01", "00", "Y"),
        (3, "2008-12-01", "02", "P"), (3, "2009-01-01", "00"),
        (4, "2008-12-01", "03"), (4, "2009-02-01", "00"),
        (5, "2008-12-01", "01"), (5, "2009-01-01", "XX"),
        (6, "2008-12-01", "01"), (6, "2009-01-01", "00"),
        (7, "2008-12-01", "02"), (7, "2009-01-01", "RA"),
    ], [(6, "01", "2009-01-01")])
    assert rows == [(datetime(2009, 1, 1), 4, 3, 1, 0.25)]


def test_streaks_restart_after_gaps_and_unknown_months(connection):
    rows = run_timeline(connection, "q03_delinquency_streaks.sql", [
        (1, "2008-11-01", "01"), (1, "2008-12-01", "02"), (1, "2009-01-01", "RA"),
        (1, "2009-03-01", "01"), (1, "2009-04-01", "02"), (1, "2009-05-01", "XX"),
        (1, "2009-06-01", "01"), (1, "2009-07-01", "02"), (1, "2009-08-01", "03"),
        (2, "2009-03-01", "01"), (2, "2009-04-01", "02"),
        (3, "2009-03-01", "01"), (3, "2009-05-01", "02"),
    ], [(1, "09", "2009-08-01")])
    assert rows == [(2008, 3, 1, 1), (2009, 2, 3, 2)]


def test_export_preserves_decimal_null_and_csv_escaping(connection, scratch_dir):
    sql_dir = scratch_dir / "queries"
    sql_dir.mkdir()
    (sql_dir / "q01.sql").write_text(
        "-- Câu hỏi: Dữ liệu mẫu?\n"
        "SELECT 123456789012345678.01 AS amount, 'Có, đủ' AS label, NULL AS missing FROM dual;",
        encoding="utf-8",
    )
    output = scratch_dir / "reports"
    output.mkdir()
    report = output / "q01.csv"
    report.write_text("AMOUNT\n0\n", encoding="utf-8")
    assert export_reports(connection, sql_dir, output) == {"q01.csv": 1}
    with report.open(encoding="utf-8", newline="") as stream:
        assert list(csv.reader(stream)) == [["AMOUNT", "LABEL", "MISSING"],
                                           ["123456789012345678.01", "Có, đủ", ""]]
    assert list(output.iterdir()) == [report]


@pytest.mark.parametrize(("query", "error"), [
    ("SELECT 1 FROM dual WHERE 1 = 0", "không trả về dòng"),
    ("SELECT LEVEL AS loan_id FROM dual CONNECT BY LEVEL <= 21", "giới hạn 20 dòng"),
    ("SELECT 1 FROM dual; SELECT 2 FROM dual", "đúng một câu truy vấn"),
])
def test_failed_run_keeps_existing_csv(connection, scratch_dir, query, error):
    sql_dir = scratch_dir / "queries"
    sql_dir.mkdir()
    (sql_dir / "q01.sql").write_text("SELECT 2 AS value FROM dual", encoding="utf-8")
    (sql_dir / "q02.sql").write_text(query, encoding="utf-8")
    output = scratch_dir / "reports"
    output.mkdir()
    existing = output / "q01.csv"
    existing.write_text("VALUE\n1\n", encoding="utf-8")

    with pytest.raises(ValueError, match=f"q02.sql: .*{error}"):
        export_reports(connection, sql_dir, output)
    assert existing.read_text(encoding="utf-8") == "VALUE\n1\n"
    assert list(output.iterdir()) == [existing]

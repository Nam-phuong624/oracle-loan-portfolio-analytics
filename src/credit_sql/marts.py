"""Triển khai và làm mới các data mart danh mục trên Oracle."""

import argparse
import json
from pathlib import Path
from tempfile import NamedTemporaryFile

import oracledb

from credit_sql.db import ROOT, connect, run_script


MART_SQL = ROOT / "sql" / "60_marts"
REPORT_FILE = ROOT / "reports" / "metrics" / "portfolio_marts.json"
REPORT_QUERIES = {
    "coverage": """
        SELECT coverage.*,
               (SELECT SUM(bytes) FROM user_segments) AS schema_segment_bytes
        FROM (
            SELECT MIN(period) AS first_period, MAX(period) AS last_period,
                   COUNT(DISTINCT period) AS periods, SUM(loan_count) AS loan_month_rows
            FROM mart_portfolio_month
        ) coverage
    """,
    "portfolio": """
        SELECT period, bucket, loan_count AS loans, upb
        FROM mart_portfolio_month
        WHERE period IN (DATE '2009-12-01', DATE '2019-12-01')
        ORDER BY period, bucket
    """,
    "roll_rate": """
        SELECT period, from_bucket, to_bucket, loan_count AS loans, rate
        FROM mart_roll_rate
        WHERE period IN (DATE '2008-06-01', DATE '2015-06-01')
        ORDER BY period, from_bucket, to_bucket
    """,
    "vintage_at_60_months": """
        SELECT vintage_year, loan_age, loans, cum_ever_d90, cum_rate
        FROM mart_vintage WHERE loan_age = 60 ORDER BY vintage_year
    """,
    "loss_severity": """
        SELECT segment_type, segment_value, loans, net_loss, removal_upb, severity
        FROM mart_loss_severity WHERE segment_type IN ('PORTFOLIO', 'VINTAGE')
        ORDER BY segment_type, segment_value
    """,
    "workout": """
        SELECT treatment, treated_loans, loans, redefaulted_loans, redefault_12m
        FROM mart_workout ORDER BY treatment
    """,
}


def install(connection: oracledb.Connection) -> None:
    for path in sorted(MART_SQL.glob("*.sql")):
        run_script(connection, path)
    with connection.cursor() as cursor:
        cursor.execute(
            """SELECT type, line, position, text FROM user_errors
               WHERE name = 'PKG_MARTS' AND attribute = 'ERROR'
               ORDER BY type, sequence"""
        )
        errors = cursor.fetchall()
    if errors:
        raise ValueError("\n".join(f"{kind} {line}:{col} {msg}" for kind, line, col, msg in errors))


def refresh(connection: oracledb.Connection) -> None:
    with connection.cursor() as cursor:
        cursor.callproc("pkg_marts.refresh_all")
        report = {}
        for section, sql in REPORT_QUERIES.items():
            cursor.execute(sql)
            columns = [column.name.lower() for column in cursor.description]
            report[section] = [dict(zip(columns, row)) for row in cursor]
    file = NamedTemporaryFile(
        mode="w", encoding="utf-8", dir=REPORT_FILE.parent, suffix=".tmp", delete=False
    )
    temporary = Path(file.name)
    try:
        with file:
            json.dump(report, file, ensure_ascii=False, indent=2, default=lambda value: value.date().isoformat())
            file.write("\n")
        connection.commit()
        temporary.replace(REPORT_FILE)
    finally:
        temporary.unlink(missing_ok=True)


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("command", choices=("install", "refresh"))
    args = parser.parse_args()
    try:
        with connect() as connection:
            if connection.username.upper() != "CREDIT_APP":
                raise ValueError("Data mart phải chạy trong schema CREDIT_APP.")
            if args.command == "install":
                install(connection)
                print("Đã triển khai năm data mart và PKG_MARTS.")
            else:
                print("Đang làm mới các data mart trên Oracle...", flush=True)
                refresh(connection)
                print(REPORT_FILE.relative_to(ROOT))
    except (OSError, ValueError, oracledb.Error) as exc:
        parser.exit(1, f"{exc}\n")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

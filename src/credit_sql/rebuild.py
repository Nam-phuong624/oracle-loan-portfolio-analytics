"""Nạp lại một lứa đã có lịch sử tháng và đối chiếu các data mart."""

import argparse
from datetime import datetime
from decimal import Decimal
from hashlib import sha256
import json
from pathlib import Path
from tempfile import NamedTemporaryFile

import oracledb
import yaml

from credit_sql.db import ROOT, connect, number_as_decimal
from credit_sql.etl import PARAMS, load_plan, load_vintages, registered_vintages


REPORT = ROOT / "reports" / "metrics" / "reproducibility.json"
LOAN_QUERIES = {
    "loan": """SELECT COUNT(*), SUM(orig_upb) FROM loan WHERE vintage_year = :vintage""",
    "loan_month": """
        SELECT COUNT(*), SUM(m.current_upb)
        FROM loan_month m JOIN loan l ON l.loan_id = m.loan_id
        WHERE l.vintage_year = :vintage
    """,
    "loan_termination": """
        SELECT COUNT(*), SUM(t.removal_upb)
        FROM loan_termination t JOIN loan l ON l.loan_id = t.loan_id
        WHERE l.vintage_year = :vintage
    """,
    "loan_loss": """
        SELECT COUNT(*), SUM(x.actual_loss)
        FROM loan_loss x JOIN loan l ON l.loan_id = x.loan_id
        WHERE l.vintage_year = :vintage
    """,
}
MART_QUERIES = {
    "mart_portfolio_month": """
        SELECT period, bucket, loan_count, upb FROM mart_portfolio_month
        ORDER BY period, bucket
    """,
    "mart_roll_rate": """
        SELECT period, from_bucket, to_bucket, loan_count, rate FROM mart_roll_rate
        ORDER BY period, from_bucket, to_bucket
    """,
    "mart_vintage": """
        SELECT vintage_year, loan_age, loans, cum_ever_d90, cum_rate FROM mart_vintage
        ORDER BY vintage_year, loan_age
    """,
    "mart_loss_severity": """
        SELECT segment_type, segment_value, loans, net_loss, removal_upb, severity
        FROM mart_loss_severity ORDER BY segment_type, segment_value
    """,
    "mart_workout": """
        SELECT treatment, loans, treated_loans, redefaulted_loans, redefault_12m
        FROM mart_workout ORDER BY treatment
    """,
}


def json_value(value: Decimal | datetime) -> str:
    if isinstance(value, Decimal):
        return format(value, "f")
    return value.isoformat()


def mart_signature(rows) -> dict:
    digest = sha256()
    count = 0
    for count, row in enumerate(rows, start=1):
        line = json.dumps(row, default=json_value, separators=(",", ":"))
        digest.update((line + "\n").encode("utf-8"))
    return {"rows": count, "sha256": digest.hexdigest()}


def snapshot(cursor: oracledb.Cursor, vintage: int) -> dict:
    report = {}
    for table, sql in LOAN_QUERIES.items():
        cursor.execute(sql, vintage=vintage)
        count, amount = cursor.fetchone()
        report[table] = {"rows": int(count), "sum_usd": None if amount is None else format(amount, ".2f")}
    for table, sql in MART_QUERIES.items():
        cursor.execute(sql)
        report[table] = mart_signature(cursor)
    return report


def publish_report(path: Path, report: dict) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    file = NamedTemporaryFile(mode="w", encoding="utf-8", dir=path.parent, delete=False)
    temporary = Path(file.name)
    try:
        with file:
            json.dump(report, file, ensure_ascii=False, indent=2)
            file.write("\n")
        temporary.replace(path)
    finally:
        temporary.unlink(missing_ok=True)


def rebuild(connection: oracledb.Connection, vintage: int, report_path: Path = REPORT) -> dict:
    if connection.username.upper() != "CREDIT_APP":
        raise ValueError("Lệnh nạp lại phải chạy trong schema CREDIT_APP.")
    configured = yaml.safe_load(PARAMS.read_text(encoding="utf-8"))["perf_vintages_loaded"]
    with connection.cursor() as cursor:
        cursor.outputtypehandler = number_as_decimal
        cursor.execute("SET TRANSACTION READ ONLY")
        try:
            orig, perf = load_plan(
                registered_vintages(cursor, "orig"), registered_vintages(cursor, "perf"),
                configured, vintage,
            )
            if not perf:
                raise ValueError(f"Lứa {vintage} chưa được cấu hình nạp lịch sử tháng.")
            before = snapshot(cursor, vintage)
            if not before["loan"]["rows"] or not before["loan_month"]["rows"]:
                raise ValueError(f"Cần nạp giải ngân và lịch sử tháng của lứa {vintage} trước khi chạy lại.")
            if not before["mart_portfolio_month"]["rows"]:
                raise ValueError("Cần làm mới data mart trước khi chạy lại.")
        finally:
            connection.rollback()

        load_vintages(cursor, "orig", orig)
        load_vintages(cursor, "perf", perf)
        print("Đang làm mới năm data mart trên Oracle...", flush=True)
        try:
            cursor.callproc("pkg_marts.refresh_all")
            after = snapshot(cursor, vintage)
            connection.commit()
        except BaseException:
            connection.rollback()
            raise

    report = {
        "vintage": vintage,
        "command": f"python -m credit_sql.rebuild --vintage {vintage}",
        "before": before,
        "after": after,
    }
    publish_report(report_path, report)
    changed = [table for table in before if before[table] != after[table]]
    if changed:
        raise ValueError(f"Chỉ số trước và sau khác nhau ở {', '.join(changed)}. Xem {report_path}.")
    return report


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--vintage", type=int, required=True, help="Năm giải ngân của lứa đã nạp")
    args = parser.parse_args()
    try:
        with connect() as connection:
            rebuild(connection, args.vintage)
    except (OSError, ValueError, oracledb.Error) as exc:
        parser.exit(1, f"{exc}\n")
    print(f"Chỉ số trước và sau khớp. Báo cáo ở {REPORT.relative_to(ROOT)}.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

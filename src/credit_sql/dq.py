"""Triển khai và chạy kiểm tra chất lượng dữ liệu trên Oracle."""

import argparse
import json
from pathlib import Path
from tempfile import NamedTemporaryFile

import oracledb

from credit_sql.db import ROOT, connect, run_script


DQ_SQL = ROOT / "sql" / "40_dq"
REPORT_FILE = ROOT / "reports" / "metrics" / "data_quality.json"


def install(connection: oracledb.Connection) -> None:
    for path in sorted(DQ_SQL.glob("*.sql")):
        run_script(connection, path)
    with connection.cursor() as cursor:
        cursor.execute(
            """SELECT type, line, position, text FROM user_errors
               WHERE name = 'PKG_DQ' AND attribute = 'ERROR' ORDER BY type, sequence"""
        )
        errors = cursor.fetchall()
    if errors:
        raise ValueError("\n".join(f"{kind} {line}:{col} {msg}" for kind, line, col, msg in errors))
    connection.commit()


def run_checks(connection: oracledb.Connection) -> dict:
    """Đọc cùng một ảnh chụp dữ liệu trong một phiên mới và lưu cả lần chạy."""
    with connection.cursor() as cursor:
        cursor.execute("SET TRANSACTION ISOLATION LEVEL SERIALIZABLE")
        run_id = cursor.var(oracledb.DB_TYPE_NUMBER)
        cursor.callproc("pkg_dq.run_all", [run_id])

        cursor.execute(
            r"""SELECT r.rule_id, r.rule_name, r.severity, r.failed_rows,
                      SYS_EXTRACT_UTC(r.checked_at),
                      CASE WHEN REGEXP_LIKE(d.check_sql, 'OVER[[:space:]]*\(', 'i') THEN 1 ELSE 0 END
               FROM dq_result r JOIN dq_rule d ON d.rule_id = r.rule_id
               WHERE r.run_id = :run_id ORDER BY r.rule_id""",
            run_id=run_id.getvalue(),
        )
        rules = [
            {
                "rule_id": rule_id,
                "rule_name": name,
                "severity": severity,
                "failed_rows": failed,
                "checked_at_utc": checked_at.isoformat(timespec="seconds") + "Z",
                "uses_window": bool(uses_window),
            }
            for rule_id, name, severity, failed, checked_at, uses_window in cursor
        ]
        cursor.execute(
            """SELECT (SELECT COUNT(*) FROM loan),
                      (SELECT COUNT(*) FROM loan_month),
                      (SELECT COUNT(*) FROM loan_termination),
                      (SELECT COUNT(*) FROM loan_loss),
                      (SELECT SUM(bytes) FROM user_segments)
               FROM dual"""
        )
        loans, months, terminations, losses, segment_bytes = cursor.fetchone()
        report = {
            "run_id": int(run_id.getvalue()),
            "scope": {
                "loan_rows": loans,
                "loan_month_rows": months,
                "loan_termination_rows": terminations,
                "loan_loss_rows": losses,
            },
            "schema_segment_bytes": segment_bytes,
            "rules": rules,
        }
    connection.commit()
    return report


def write_report(report: dict) -> None:
    temporary = NamedTemporaryFile(
        mode="w", encoding="utf-8", dir=REPORT_FILE.parent, suffix=".tmp", delete=False
    )
    temporary_path = Path(temporary.name)
    try:
        with temporary:
            json.dump(report, temporary, ensure_ascii=False, indent=2)
            temporary.write("\n")
        temporary_path.replace(REPORT_FILE)
    finally:
        temporary_path.unlink(missing_ok=True)


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("command", choices=("install", "run"))
    args = parser.parse_args()
    try:
        with connect() as connection:
            if connection.username.upper() != "CREDIT_APP":
                raise ValueError("Kiểm tra chất lượng phải chạy trong schema CREDIT_APP.")
            if args.command == "install":
                install(connection)
                print("Đã triển khai PKG_DQ và danh mục quy tắc.")
            else:
                print("Đang kiểm tra chất lượng dữ liệu trên Oracle...", flush=True)
                report = run_checks(connection)
                print(f"Lần chạy {report['run_id']}: {len(report['rules'])} kết quả.")
                write_report(report)
                print(REPORT_FILE.relative_to(ROOT))
    except (OSError, ValueError, oracledb.Error) as exc:
        parser.exit(1, f"{exc}\n")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

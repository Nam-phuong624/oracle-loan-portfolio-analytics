"""Triển khai dự phòng ECL và xuất kết quả tổng hợp từ Oracle."""

import argparse
import json
from datetime import datetime
from pathlib import Path
from tempfile import NamedTemporaryFile

import oracledb
import yaml

from credit_sql.db import ROOT, connect, run_script


SQL_DIR = ROOT / "sql" / "70_plsql"
REPORT_FILE = ROOT / "reports" / "metrics" / "provisioning.json"


def install(connection: oracledb.Connection) -> None:
    for path in sorted(SQL_DIR.glob("pkg_provision*.sql")):
        run_script(connection, path)
    with connection.cursor() as cursor:
        errors = cursor.execute(
            """SELECT type, line, position, text FROM user_errors
               WHERE name = 'PKG_PROVISION' AND attribute = 'ERROR' ORDER BY type, sequence"""
        ).fetchall()
    if errors:
        raise ValueError("\n".join(f"{kind} {line}:{col} {msg}" for kind, line, col, msg in errors))
    connection.commit()


def refresh(connection: oracledb.Connection, periods: list[datetime]) -> None:
    with connection.cursor() as cursor:
        scenarios = [
            {"scenario_code": code, "roll_from": start.date().isoformat(), "roll_through": end.date().isoformat()}
            for code, start, end in cursor.execute(
                """SELECT scenario_code, roll_from, roll_through FROM stress_scenario
                   ORDER BY DECODE(scenario_code, 'BASE', 1, 'ADVERSE', 2, 3)"""
            )
        ]
        results = []
        for period in periods:
            cursor.callproc("pkg_provision.refresh_period", [period])
            cursor.execute(
                """SELECT scenario_code, stage, COUNT(*) AS loans, SUM(ead) AS ead_usd,
                          SUM(ecl) AS ecl_usd, MIN(pd_12m) AS min_pd_12m, MAX(pd_12m) AS max_pd_12m
                   FROM ecl_loan WHERE period = :period
                   GROUP BY scenario_code, ROLLUP(stage)
                   ORDER BY DECODE(scenario_code, 'BASE', 1, 'ADVERSE', 2, 3), stage NULLS FIRST""",
                period=period,
            )
            columns = [column.name.lower() for column in cursor.description]
            results.append({
                "period": period.date().isoformat(),
                "results": [dict(zip(columns, row)) for row in cursor],
            })

    REPORT_FILE.parent.mkdir(parents=True, exist_ok=True)
    output = NamedTemporaryFile(mode="w", encoding="utf-8", dir=REPORT_FILE.parent, delete=False)
    temporary = Path(output.name)
    try:
        with output:
            json.dump({"scenarios": scenarios, "periods": results}, output, ensure_ascii=False, indent=2)
            output.write("\n")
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
                raise ValueError("Dự phòng phải chạy trong schema CREDIT_APP.")
            if args.command == "install":
                install(connection)
                print("Đã triển khai PKG_PROVISION.")
            else:
                params = yaml.safe_load((ROOT / "config" / "params.yaml").read_text(encoding="utf-8"))
                periods = [datetime.fromisoformat(str(period)) for period in params["reporting_periods"]]
                refresh(connection, periods)
                print(REPORT_FILE.relative_to(ROOT))
    except (OSError, ValueError, oracledb.Error) as exc:
        parser.exit(1, f"{exc}\n")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

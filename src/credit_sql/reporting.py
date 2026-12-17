"""Triển khai các view báo cáo Power BI trong schema CREDIT_APP."""

import argparse

import oracledb

from credit_sql.db import ROOT, connect, run_script


REPORTING_SQL = ROOT / "sql" / "90_reporting"


def install(connection: oracledb.Connection) -> int:
    if connection.username.upper() != "CREDIT_APP":
        raise ValueError("View báo cáo phải được triển khai trong schema CREDIT_APP.")
    return sum(run_script(connection, path) for path in sorted(REPORTING_SQL.glob("*.sql")))


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("command", choices=("install",))
    parser.parse_args()
    try:
        with connect() as connection:
            count = install(connection)
        print(f"Đã triển khai {count} view báo cáo.")
    except (OSError, ValueError, oracledb.Error) as exc:
        parser.exit(1, f"{exc}\n")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

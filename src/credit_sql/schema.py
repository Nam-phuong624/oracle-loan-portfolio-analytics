"""Cài đặt mô hình khoản vay trong schema ứng dụng Oracle."""

import argparse

import oracledb

from credit_sql.db import ROOT, connect, run_script


SCHEMA_SQL = ROOT / "sql" / "20_schema"
SCRIPTS = (
    "01_reference_tables.sql",
    "02_core_tables.sql",
    "03_column_comments.sql",
    "04_reference_data.sql",
)


def install() -> None:
    with connect() as connection:
        if connection.username.upper() != "CREDIT_APP":
            raise ValueError("Mô hình khoản vay phải được tạo trong schema CREDIT_APP.")
        for name in SCRIPTS:
            try:
                count = run_script(connection, SCHEMA_SQL / name)
            except oracledb.Error as exc:
                raise ValueError(f"{name}: {exc}") from exc
            print(f"{name}: {count} câu lệnh", flush=True)
        connection.commit()


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.parse_args()
    try:
        install()
    except (OSError, ValueError, oracledb.Error) as exc:
        parser.exit(1, f"{exc}\n")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

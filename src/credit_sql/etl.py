"""Triển khai và nạp dữ liệu Freddie Mac theo lứa."""

import argparse
import re
from collections.abc import Sequence

import oracledb
import yaml

from credit_sql.db import ROOT, connect, run_script


ETL_SQL = ROOT / "sql" / "30_etl"
PARAMS = ROOT / "config" / "params.yaml"


def install(connection: oracledb.Connection) -> None:
    if connection.username.upper() != "CREDIT_APP":
        raise ValueError("Quy trình nạp phải chạy trong schema CREDIT_APP.")
    run_script(connection, ROOT / "sql" / "20_schema" / "04_reference_data.sql")
    connection.commit()
    for path in sorted(ETL_SQL.glob("*.sql")):
        run_script(connection, path)
    with connection.cursor() as cursor:
        cursor.execute(
            """SELECT type, line, position, text FROM user_errors
               WHERE name = 'PKG_ETL' AND attribute = 'ERROR' ORDER BY type, sequence"""
        )
        errors = cursor.fetchall()
    if errors:
        raise ValueError("\n".join(f"{kind} {line}:{col} {msg}" for kind, line, col, msg in errors))


def registered_vintages(cursor: oracledb.Cursor, feed: str) -> list[int]:
    cursor.execute(
        """SELECT location FROM user_external_locations
           WHERE table_name = :table_name ORDER BY location""",
        table_name=f"EXT_{feed.upper()}",
    )
    pattern = re.compile(rf"sample_{re.escape(feed)}_([0-9]{{4}})\.txt")
    vintages = []
    for (location,) in cursor:
        match = pattern.fullmatch(location)
        if match is None:
            raise ValueError(f"Tên tệp nguồn không hợp lệ: {location}")
        vintages.append(int(match[1]))
    if not vintages:
        raise ValueError(f"EXT_{feed.upper()} chưa có tệp nguồn.")
    return vintages


def load_plan(
    orig: Sequence[int], perf: Sequence[int], configured: Sequence[int], vintage: int | None
) -> tuple[Sequence[int], Sequence[int]]:
    missing_orig = sorted(set(configured) - set(orig))
    if missing_orig or set(perf) != set(configured):
        raise ValueError(
            f"Cấu hình và bảng nguồn không khớp. Thiếu origination: {missing_orig}. "
            f"Performance đăng ký: {list(perf)}, cấu hình: {list(configured)}."
        )
    if vintage is None:
        return orig, perf
    if vintage not in orig:
        raise ValueError(f"EXT_ORIG không có lứa {vintage}.")
    return [vintage], [vintage] if vintage in perf else []


def load_vintages(cursor: oracledb.Cursor, feed: str, vintages: Sequence[int]) -> None:
    procedure, step = {
        "orig": ("load_orig", "LOAN"),
        "perf": ("load_perf", "LOAN_MONTH"),
    }[feed]
    for vintage in vintages:
        print(f"Nạp {step} lứa {vintage}...", flush=True)
        cursor.callproc(f"pkg_etl.{procedure}", [vintage])
        cursor.execute(
            """SELECT rows_processed, message FROM etl_run_log
               WHERE step = :step AND vintage = :vintage AND status = 'SUCCESS'
               ORDER BY run_id DESC FETCH FIRST 1 ROW ONLY""",
            step=step, vintage=vintage,
        )
        loaded, message = cursor.fetchone()
        print(f"{step} {vintage}: {loaded:,} dòng ({message})", flush=True)


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    selection = parser.add_mutually_exclusive_group()
    selection.add_argument("--install-only", action="store_true", help="Chỉ triển khai đối tượng Oracle")
    selection.add_argument("--vintage", type=int, help="Chỉ nạp lứa được chọn")
    args = parser.parse_args()
    try:
        with connect() as connection, connection.cursor() as cursor:
            install(connection)
            if not args.install_only:
                configured = yaml.safe_load(PARAMS.read_text(encoding="utf-8"))["perf_vintages_loaded"]
                orig, perf = load_plan(
                    registered_vintages(cursor, "orig"), registered_vintages(cursor, "perf"),
                    configured, args.vintage,
                )
                load_vintages(cursor, "orig", orig)
                load_vintages(cursor, "perf", perf)
                print("Thu thập thống kê Oracle...", flush=True)
                cursor.callproc("pkg_etl.gather_stats")
    except (OSError, ValueError, oracledb.Error) as exc:
        parser.exit(1, f"{exc}\n")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

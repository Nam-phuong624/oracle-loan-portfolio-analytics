"""Chạy truy vấn phân tích trên Oracle và xuất CSV tổng hợp."""

import argparse
import csv
from contextlib import ExitStack
from decimal import Decimal
from pathlib import Path
from tempfile import NamedTemporaryFile
from typing import TextIO

import oracledb

from credit_sql.db import ROOT, connect, split_sql


QUERY_DIR = ROOT / "sql" / "50_analytics"
REPORT_DIR = ROOT / "reports" / "analytics"


def _number_as_decimal(cursor: oracledb.Cursor, metadata: oracledb.FetchInfo):
    if metadata.type_code == oracledb.DB_TYPE_NUMBER:
        return cursor.var(Decimal, arraysize=cursor.arraysize)
    return None


def _write_query(cursor: oracledb.Cursor, path: Path, output: TextIO) -> int:
    statements = list(split_sql(path.read_text(encoding="utf-8-sig")))
    if len(statements) != 1:
        raise ValueError("File phải chứa đúng một câu truy vấn.")
    cursor.execute(statements[0])
    if cursor.description is None:
        raise ValueError("Câu SQL phải trả về một tập kết quả.")

    headers = [column.name for column in cursor.description]
    loan_level = bool({name.upper() for name in headers} & {"LOAN_ID", "LOAN_SEQ_NO"})
    writer = csv.writer(output, lineterminator="\n")
    writer.writerow(headers)
    count = 0
    for count, row in enumerate(cursor, start=1):
        if loan_level and count > 20:
            raise ValueError("Báo cáo cấp khoản vay vượt giới hạn 20 dòng.")
        writer.writerow([format(value, "f") if isinstance(value, Decimal) else value for value in row])
    if count == 0:
        raise ValueError("Truy vấn không trả về dòng dữ liệu.")
    return count


def export_reports(
    connection: oracledb.Connection, query_dir: Path = QUERY_DIR, report_dir: Path = REPORT_DIR
) -> dict[str, int]:
    """Dùng phiên Oracle mới và chỉ cập nhật CSV sau khi tất cả truy vấn thành công."""
    queries = sorted(query_dir.glob("q*.sql"))
    if not queries:
        raise ValueError(f"Không tìm thấy truy vấn trong {query_dir}.")

    report_dir.mkdir(parents=True, exist_ok=True)
    counts = {}
    staged = {}
    with ExitStack() as cleanup:
        with connection.cursor() as cursor:
            cursor.execute("SET TRANSACTION READ ONLY")
            try:
                cursor.outputtypehandler = _number_as_decimal
                for path in queries:
                    filename = f"{path.stem}.csv"
                    try:
                        # File thừa hưởng quyền truy cập từ chính thư mục báo cáo trên Windows.
                        with NamedTemporaryFile(mode="w", encoding="utf-8", newline="", dir=report_dir,
                                                prefix=".analytics-", suffix=".tmp", delete=False) as output:
                            staged[filename] = Path(output.name)
                            cleanup.callback(staged[filename].unlink, missing_ok=True)
                            counts[filename] = _write_query(cursor, path, output)
                    except (OSError, ValueError, oracledb.Error) as exc:
                        raise ValueError(f"{path.name}: {exc}") from exc
                    print(f"{filename}: {counts[filename]} dòng", flush=True)
            finally:
                connection.rollback()
        for filename, temporary_file in staged.items():
            temporary_file.replace(report_dir / filename)
    return counts


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.parse_args()
    try:
        with connect() as connection:
            if connection.username.upper() != "CREDIT_APP":
                raise ValueError("Truy vấn phân tích phải chạy trong schema CREDIT_APP.")
            export_reports(connection)
    except (OSError, ValueError, oracledb.Error) as exc:
        parser.exit(1, f"{exc}\n")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

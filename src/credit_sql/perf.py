"""So sánh execution plan Oracle trước và sau khi bật các index phân tích."""

from __future__ import annotations

import argparse
import json
import re
from collections import Counter
from contextlib import ExitStack
from dataclasses import dataclass
from pathlib import Path
from tempfile import NamedTemporaryFile
from uuid import uuid4

import oracledb

from credit_sql.db import ROOT, connect, run_script, split_sql


SQL_DIR = ROOT / "sql" / "80_perf"
REPORT_DIR = ROOT / "reports" / "perf"
INDEXES = (
    "IX_LOAN_STATE_VINTAGE_UPB",
    "IX_LOAN_FIRST_PAY_MONTH",
    "IX_LT_MONTH_CODE_UPB",
    "IX_ECL_PERIOD_STAGE_AMOUNTS",
    "IX_LM_D90_REO_MONTH_UPB",
)
PLAN_CURSOR = re.compile(r"^SQL_ID\s+(\w+),\s+child number\s+(\d+)\s*$", re.MULTILINE)


@dataclass
class Measurement:
    rows: list[tuple]
    plan: str
    buffer_gets: int
    elapsed_ms: float
    objects: set[str]


def measure(cursor: oracledb.Cursor, sql: str, binds: dict) -> Measurement:
    """Đọc hết kết quả ở hai lượt rồi lấy thống kê của cursor vừa chạy."""
    # Comment riêng tránh chia sẻ thống kê LAST với phiên khác chạy cùng truy vấn.
    statement = f"/* perf {uuid4().hex} */\n{sql}"
    cursor.execute(statement, binds)
    cursor.fetchall()
    cursor.execute(statement, binds)
    rows = cursor.fetchall()

    cursor.execute("""
        SELECT plan_table_output
        FROM TABLE(DBMS_XPLAN.DISPLAY_CURSOR(NULL, NULL, 'ALLSTATS LAST'))
    """)
    plan = "\n".join(line or "" for (line,) in cursor) + "\n"
    match = PLAN_CURSOR.search(plan)
    if not match or "Plan hash value" not in plan or "A-Rows" not in plan:
        raise ValueError("Oracle không trả về thống kê thực thi của cursor.")

    cursor.execute("""
        SELECT id, last_cr_buffer_gets + last_cu_buffer_gets, last_elapsed_time, object_name
        FROM v$sql_plan_statistics_all
        WHERE sql_id = :sql_id AND child_number = :child AND last_starts > 0
        ORDER BY id
    """, sql_id=match[1], child=int(match[2]))
    operations = cursor.fetchall()
    if not operations or operations[0][0] != 0:
        raise ValueError("Thiếu thống kê tại nút gốc của execution plan.")
    _, buffer_gets, elapsed_us, _ = operations[0]
    if not buffer_gets or elapsed_us is None:
        raise ValueError("Thiếu buffer gets hoặc thời gian thực thi tại nút gốc.")
    objects = {name for _, _, _, name in operations if name}
    return Measurement(rows, plan, buffer_gets, elapsed_us / 1000, objects)


def validate_results(query_id: str, before: list[tuple], after: list[tuple]) -> None:
    if not before or Counter(before) != Counter(after):
        raise ValueError(f"{query_id}: kết quả trống hoặc thay đổi giữa hai lượt đo.")


def _measure_workload(cursor: oracledb.Cursor, queries: list[Path], loan_seq_no: str):
    measurements = {}
    for path in queries:
        description, *body = path.read_text(encoding="utf-8-sig").splitlines()
        (sql,) = split_sql("\n".join(body))
        binds = {"loan_seq_no": loan_seq_no} if path.stem == "q01_loan_lookup" else {}
        try:
            measurements[path] = (description.removeprefix("-- "), measure(cursor, sql, binds))
        except (ValueError, oracledb.Error) as exc:
            raise ValueError(f"{path.stem}: {exc}") from exc
    return measurements


def _index_visibility(cursor: oracledb.Cursor) -> dict[str, str]:
    cursor.execute("SELECT index_name, visibility FROM user_indexes")
    return dict(cursor.fetchall())


def _set_visibility(cursor: oracledb.Cursor, settings: dict[str, str]) -> None:
    current = _index_visibility(cursor)
    for name in INDEXES:
        if name in settings and settings[name] != current.get(name):
            cursor.execute(f"ALTER INDEX {name} {settings[name]}")


def _segment_bytes(cursor: oracledb.Cursor) -> int:
    cursor.execute("SELECT NVL(SUM(bytes), 0) FROM user_segments")
    (allocated,) = cursor.fetchone()
    if allocated > 10 * 1024**3:
        raise ValueError("Schema vượt giới hạn 10 GiB dung lượng segment.")
    return allocated


def _publish(files: dict[Path, str]) -> None:
    # Ghi đủ vào file tạm trước khi thay thế các file, manifest được thay cuối.
    with ExitStack() as cleanup:
        staged = {}
        for path, content in files.items():
            with NamedTemporaryFile(
                mode="w", encoding="utf-8", newline="\n", dir=path.parent,
                prefix=".perf-", suffix=".tmp", delete=False,
            ) as output:
                staged[path] = Path(output.name)
                cleanup.callback(staged[path].unlink, missing_ok=True)
                output.write(content)
        for path, temporary in staged.items():
            temporary.replace(path)


def benchmark(connection: oracledb.Connection) -> dict:
    """Chạy trong phiên riêng, khi dữ liệu phân tích đang ổn định."""
    if connection.username.upper() != "CREDIT_APP":
        raise ValueError("Phải chạy benchmark trong schema CREDIT_APP.")
    queries = sorted(SQL_DIR.glob("q*.sql"))
    REPORT_DIR.mkdir(parents=True, exist_ok=True)

    with connection.cursor() as cursor:
        cursor.execute("ALTER SESSION SET optimizer_use_invisible_indexes = FALSE")
        cursor.execute("""
            SELECT loan_seq_no FROM loan
            WHERE loan_id = (SELECT MIN(loan_id) FROM loan)
        """)
        sample_loan = cursor.fetchone()
        if sample_loan is None:
            raise ValueError("LOAN chưa có dữ liệu để chạy truy vấn tra cứu.")
        (loan_seq_no,) = sample_loan
        initial_bytes = _segment_bytes(cursor)
        original_visibility = _index_visibility(cursor)
        try:
            run_script(connection, SQL_DIR / "01_indexes.sql")
            cursor.execute("""
                SELECT table_name FROM user_tables
                WHERE table_name IN ('COLLECTION_QUEUE', 'ECL_LOAN', 'MART_ROLL_RATE')
                  AND last_analyzed IS NULL
            """)
            for (table,) in cursor.fetchall():
                cursor.callproc("DBMS_STATS.GATHER_TABLE_STATS", [connection.username, table])
            schema_bytes = _segment_bytes(cursor)
            cursor.execute("""
                SELECT segment_name, SUM(bytes)
                FROM user_segments
                WHERE segment_type IN ('INDEX', 'INDEX PARTITION')
                GROUP BY segment_name
            """)
            allocated = dict(cursor.fetchall())
            index_bytes = {name: allocated.get(name, 0) for name in INDEXES}

            _set_visibility(cursor, dict.fromkeys(INDEXES, "INVISIBLE"))
            print("Đo với index mới INVISIBLE", flush=True)
            before = _measure_workload(cursor, queries, loan_seq_no)
            _set_visibility(cursor, dict.fromkeys(INDEXES, "VISIBLE"))
            print("Đo với index mới VISIBLE", flush=True)
            after = _measure_workload(cursor, queries, loan_seq_no)
            visible_indexes = {name for name, state in _index_visibility(cursor).items()
                               if state == "VISIBLE"}

            results = {"schema_bytes_before_run": initial_bytes, "schema_bytes": schema_bytes,
                       "index_bytes": index_bytes, "queries": []}
            files = {}
            for path, (description, first) in before.items():
                _, second = after[path]
                validate_results(path.stem, first.rows, second.rows)
                objects = second.objects & visible_indexes
                if "LOAN_MONTH" in first.objects and "PARTITION RANGE SINGLE" in second.plan:
                    objects.add("LOAN_MONTH")
                entry = {
                    "id": path.stem,
                    "description": description,
                    "sql_file": path.relative_to(ROOT).as_posix(),
                    "objects": sorted(objects),
                }
                for side, measurement in (("before", first), ("after", second)):
                    plan_file = REPORT_DIR / f"{path.stem}_{side}.txt"
                    files[plan_file] = measurement.plan
                    entry[side] = {
                        "buffer_gets": measurement.buffer_gets,
                        "elapsed_ms": measurement.elapsed_ms,
                        "plan_file": plan_file.relative_to(ROOT).as_posix(),
                    }
                results["queries"].append(entry)
            files[REPORT_DIR / "benchmark.json"] = json.dumps(results, ensure_ascii=False, indent=2) + "\n"
            _publish(files)
        except (Exception, KeyboardInterrupt):
            # Index vừa tạo vẫn INVISIBLE khi một lượt đo bị lỗi.
            current = _index_visibility(cursor)
            _set_visibility(cursor, {name: original_visibility.get(name, "INVISIBLE")
                                     for name in INDEXES if name in current})
            raise

    for entry in results["queries"]:
        left, right = entry["before"]["buffer_gets"], entry["after"]["buffer_gets"]
        print(f"{entry['id']}: {left:,} → {right:,} buffer gets ({left / right:.2f}x)")
    return results


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.parse_args()
    try:
        with connect() as connection:
            benchmark(connection)
    except (OSError, ValueError, oracledb.Error) as exc:
        parser.exit(1, f"{exc}\n")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

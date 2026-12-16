"""Đăng ký dữ liệu Freddie Mac trong Oracle và xuất hồ sơ tổng hợp."""

from __future__ import annotations

import argparse
import json
import re
from collections import Counter
from pathlib import Path

import oracledb
import yaml

from credit_sql.db import ROOT, connect, split_sql


SQL_DIR = ROOT / "sql" / "10_staging"
PARAMS = ROOT / "config" / "params.yaml"
METRICS = ROOT / "reports" / "metrics" / "data_profile.json"
DOCUMENT = ROOT / "docs" / "data_profile.md"
SENTINEL_PREFIX = "SENTINEL_"


def source_files(
    data_dir: Path, perf_vintages: list[int]
) -> tuple[dict[int, Path], dict[int, Path]]:
    """Chọn mọi tệp origination và đúng các lứa performance được cấu hình."""
    orig = {}
    for path in sorted(data_dir.glob("sample_orig_*.txt")):
        if path.is_file():
            match = re.fullmatch(r"sample_orig_([0-9]{4})\.txt", path.name)
            if not match:
                raise ValueError(f"Tên tệp origination không đúng định dạng: {path.name}")
            orig[int(match[1])] = path

    if not orig:
        raise ValueError(f"Không có tệp sample_orig_*.txt trong {data_dir}")
    if not perf_vintages or any(
        type(year) is not int or not 1000 <= year <= 9999 for year in perf_vintages
    ):
        raise ValueError("perf_vintages_loaded phải chứa các năm gồm 4 chữ số.")
    perf = {
        year: data_dir / f"sample_perf_{year}.txt" for year in sorted(set(perf_vintages))
    }
    missing = [path.name for path in perf.values() if not path.is_file()]
    if missing:
        raise ValueError(f"Thiếu tệp performance: {', '.join(missing)}")
    return orig, perf


def create_external_table(cursor: oracledb.Cursor, script: str, files: dict[int, Path]) -> None:
    locations = ",\n        ".join(f"'{path.name}'" for path in files.values())
    template = (SQL_DIR / script).read_text(encoding="utf-8")
    for statement in split_sql(template.replace("{{locations}}", locations)):
        cursor.execute(statement)


def profile_table(cursor: oracledb.Cursor, script: str, files: dict[int, Path]) -> dict:
    query = (SQL_DIR / script).read_text(encoding="utf-8")
    rows_by_vintage = {}
    counts = Counter()
    for year, path in files.items():
        cursor.execute(query, filename=path.name)
        results = dict(zip((column.name for column in cursor.description), cursor.fetchone()))
        rows_by_vintage[year] = results.pop("ROW_COUNT")
        counts.update(results)
        print(f"{path.name} - {rows_by_vintage[year]:,} dòng", flush=True)

    total = sum(rows_by_vintage.values())
    nulls = {}
    sentinels = {}
    for key, count in counts.items():
        if key.startswith(SENTINEL_PREFIX):
            column, code = key.removeprefix(SENTINEL_PREFIX).rsplit("_", 1)
            sentinels.setdefault(column, {})[code] = count
        else:
            nulls[key] = {"count": count, "rate": count / total if total else None}
    return {
        "rows": total,
        "rows_by_vintage": rows_by_vintage,
        "nulls": nulls,
        "sentinels": sentinels,
    }


def render_document(orig: dict, perf: dict) -> str:
    orig_years = orig["rows_by_vintage"]
    perf_years = perf["rows_by_vintage"]
    lines = [
        "# Hồ sơ dữ liệu Freddie Mac",
        "",
        "Nguồn là bản mẫu Freddie Mac Single-Family Loan-Level Dataset về các khoản vay mua nhà ở Mỹ.",
        f"`EXT_ORIG` đọc {orig['rows']:,} dòng từ {len(orig_years)} tệp origination.",
        f"`EXT_PERF` đọc {perf['rows']:,} dòng từ {len(perf_years)} tệp performance.",
        "",
    ]
    if 2017 not in orig_years:
        lines += [
            "Lứa 2017 thiếu trong bản tải về vì gói mẫu 2017 trên máy trùng với gói 2016.",
            "",
        ]
    lines += [
        "## Số dòng theo lứa giải ngân",
        "",
        "Năm lấy từ tên tệp nguồn. Dấu — là lứa nằm ngoài phạm vi đọc của bảng.",
        "",
        "| Lứa | Origination | Performance |",
        "| ---: | ---: | ---: |",
    ]
    for year in sorted(orig_years.keys() | perf_years.keys()):
        orig_rows = f"{orig_years[year]:,}" if year in orig_years else "—"
        perf_rows = f"{perf_years[year]:,}" if year in perf_years else "—"
        lines.append(f"| {year} | {orig_rows} | {perf_rows} |")

    lines += [
        "",
        "## Trường trống",
        "",
        "Ba cột có nhiều giá trị trống nhất ở mỗi bảng. Tỷ lệ lấy số dòng có giá trị NULL chia cho",
        "tổng số dòng của bảng. Trình đọc bỏ khoảng trắng ở hai đầu trường.",
        "",
        "| Bảng | Cột | Số dòng trống | Tỷ lệ |",
        "| --- | --- | ---: | ---: |",
    ]
    tables = (("EXT_ORIG", orig), ("EXT_PERF", perf))
    for table, stats in tables:
        top_nulls = sorted(stats["nulls"].items(), key=lambda item: -item[1]["count"])[:3]
        for column, missing in top_nulls:
            rate = f"{missing['rate']:.2%}" if missing["rate"] is not None else "—"
            lines.append(f"| `{table}` | `{column}` | {missing['count']:,} | {rate} |")

    lines += [
        "",
        "## Mã đặc biệt",
        "",
        "Các giá trị `9999` và `999` biểu thị dữ liệu không có ở các trường tương ứng.",
        "Trong `DELINQ_CODE`, `RA` là bất động sản do bên cho vay sở hữu (REO), còn `XX` là trạng thái không rõ.",
        "Các mã này được đếm riêng và giữ nguyên trong staging.",
        "",
        "| Bảng | Cột | Mã | Số dòng |",
        "| --- | --- | --- | ---: |",
    ]
    for table, stats in tables:
        for column, codes in stats["sentinels"].items():
            for code, count in codes.items():
                lines.append(f"| `{table}` | `{column}` | `{code}` | {count:,} |")

    lines += [
        "",
        "## Tái lập",
        "",
        "Sau khi thiết lập Oracle và chuẩn bị tệp nguồn, chạy `python -m credit_sql.staging`.",
        "Lệnh đọc danh sách lứa performance từ `config/params.yaml` và quét từng tệp trên Oracle.",
        "Kết quả đếm của mọi cột nằm trong [data_profile.json](../reports/metrics/data_profile.json).",
        "",
    ]
    return "\n".join(lines)


def run() -> None:
    params = yaml.safe_load(PARAMS.read_text(encoding="utf-8"))
    orig_files, perf_files = source_files(ROOT / params["data_dir"], params["perf_vintages_loaded"])
    with connect() as connection, connection.cursor() as cursor:
        if connection.username.upper() != "CREDIT_APP":
            raise ValueError("External table phải được tạo trong schema CREDIT_APP.")
        create_external_table(cursor, "01_ext_orig.sql", orig_files)
        create_external_table(cursor, "02_ext_perf.sql", perf_files)
        orig = profile_table(cursor, "03_profile_orig.sql", orig_files)
        perf = profile_table(cursor, "04_profile_perf.sql", perf_files)

    profile = {
        "orig_rows": orig["rows"],
        "perf_rows": perf["rows"],
        "orig_rows_by_vintage": orig["rows_by_vintage"],
        "perf_rows_by_vintage": perf["rows_by_vintage"],
        "nulls": {"EXT_ORIG": orig["nulls"], "EXT_PERF": perf["nulls"]},
        "sentinels": {"EXT_ORIG": orig["sentinels"], "EXT_PERF": perf["sentinels"]},
    }
    document = render_document(orig, perf)
    METRICS.parent.mkdir(parents=True, exist_ok=True)
    DOCUMENT.parent.mkdir(parents=True, exist_ok=True)
    METRICS.write_text(json.dumps(profile, indent=2) + "\n", encoding="utf-8")
    DOCUMENT.write_text(document, encoding="utf-8")


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.parse_args()
    try:
        run()
    except (OSError, ValueError, oracledb.Error) as exc:
        parser.exit(1, f"{exc}\n")


if __name__ == "__main__":
    main()

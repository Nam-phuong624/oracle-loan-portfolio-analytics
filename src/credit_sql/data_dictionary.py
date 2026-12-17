"""Xuất từ điển bảng và cột trong schema ứng dụng Oracle."""

import argparse
from itertools import groupby
from operator import itemgetter

import oracledb

from credit_sql.db import ROOT, connect


DOCUMENT = ROOT / "docs" / "data_dictionary.md"
TABLE_COLUMNS = r"""
    SELECT t.table_name, tc.comments, c.column_name,
           CASE
               WHEN c.data_type IN ('CHAR', 'VARCHAR2') THEN
                   c.data_type || '(' || c.char_length ||
                   CASE c.char_used WHEN 'C' THEN ' CHAR)' ELSE ' BYTE)' END
               WHEN c.data_type IN ('NCHAR', 'NVARCHAR2') THEN
                   c.data_type || '(' || c.char_length || ')'
               WHEN c.data_type = 'NUMBER' AND c.data_scale IS NOT NULL THEN
                   'NUMBER(' || COALESCE(TO_CHAR(c.data_precision), '*') ||
                   CASE WHEN c.data_scale = 0 AND c.data_precision IS NOT NULL THEN ')'
                        ELSE ',' || c.data_scale || ')' END
               WHEN c.data_type = 'RAW' THEN 'RAW(' || c.data_length || ')'
               ELSE c.data_type
           END AS column_type,
           c.nullable, pk.position, cc.comments
    FROM user_tables t
    JOIN user_tab_comments tc ON tc.table_name = t.table_name
    JOIN user_tab_columns c ON c.table_name = t.table_name
    LEFT JOIN user_col_comments cc
           ON cc.table_name = c.table_name AND cc.column_name = c.column_name
    LEFT JOIN (
        SELECT k.table_name, kc.column_name, kc.position
        FROM user_constraints k
        JOIN user_cons_columns kc ON kc.constraint_name = k.constraint_name
                                 AND kc.table_name = k.table_name
        WHERE k.constraint_type = 'P'
    ) pk ON pk.table_name = c.table_name AND pk.column_name = c.column_name
    WHERE NOT EXISTS (SELECT 1 FROM user_external_tables e WHERE e.table_name = t.table_name)
      AND NOT EXISTS (SELECT 1 FROM user_mviews m WHERE m.container_name = t.table_name)
      AND NOT REGEXP_LIKE(t.table_name, '^(ERR\$_|BIN\$|MLOG\$_|RUPD\$_|SYS_|DR\$)')
    ORDER BY t.table_name, c.column_id
"""


def markdown_comment(comment: str | None) -> str:
    if comment is None:
        return "—"
    return " ".join(comment.split()).replace("\\", "\\\\").replace("|", r"\|")


def render_dictionary(rows) -> str:
    tables = []
    for (table, comment), columns in groupby(rows, key=itemgetter(0, 1)):
        lines = [
            f"## {table}", "", markdown_comment(comment), "",
            "| Cột | Kiểu Oracle | Cho phép NULL | Vị trí khóa chính | Chú thích |",
            "|---|---|---|---:|---|",
        ]
        for _, _, column, data_type, nullable, position, description in columns:
            lines.append(
                f"| `{column}` | `{data_type}` | {'Có' if nullable == 'Y' else 'Không'} "
                f"| {position or '—'} | {markdown_comment(description)} |"
            )
        tables.append("\n".join(lines))
    if not tables:
        raise ValueError("Schema chưa có bảng để xuất từ điển.")
    introduction = (
        "# Từ điển dữ liệu\n\n"
        "Danh mục bảng trong schema `CREDIT_APP`, gồm cả bảng tạm dùng khi nạp. "
        "Chú thích lấy từ `USER_TAB_COMMENTS` và `USER_COL_COMMENTS`. "
        "Cột được trình bày theo thứ tự khai báo. Vị trí khóa chính bắt đầu từ 1.\n\n"
        "Tạo lại bằng `python -m credit_sql.data_dictionary`."
    )
    return "\n\n".join([introduction, *tables]) + "\n"


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.parse_args()
    try:
        with connect() as connection, connection.cursor() as cursor:
            if connection.username.upper() != "CREDIT_APP":
                raise ValueError("Từ điển dữ liệu phải được xuất từ schema CREDIT_APP.")
            cursor.execute(TABLE_COLUMNS)
            document = render_dictionary(cursor)
        DOCUMENT.write_text(document, encoding="utf-8")
    except (OSError, ValueError, oracledb.Error) as exc:
        parser.exit(1, f"{exc}\n")
    print(DOCUMENT.relative_to(ROOT))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

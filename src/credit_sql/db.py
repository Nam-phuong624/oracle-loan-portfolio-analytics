"""Kết nối Oracle và thực thi các script SQL của dự án."""

from __future__ import annotations

import argparse
import re
from collections.abc import Iterator, Mapping
from decimal import Decimal
from pathlib import Path

import oracledb


ROOT = Path(__file__).resolve().parents[2]
ENV_FILE = ROOT / ".env"
ADMIN_SQL = ROOT / "sql" / "00_admin"

_COMMENT = r"--[^\r\n]*|/\*.*?\*/"
_SCRIPT_TOKEN = re.compile(
    rf"(?P<comment>{_COMMENT})"
    r"""|\bN?Q'(?:\[.*?\]'|\{.*?\}'|\(.*?\)'|<.*?>'|(?P<quote>[^\s]).*?(?P=quote)')"""
    r"""|'(?:''|[^'])*'|"(?:""|[^"])*" """
    r"|(?P<slash>^[ \t]*/[ \t]*(?=\r?$))|(?P<semicolon>;)",
    re.DOTALL | re.IGNORECASE | re.MULTILINE | re.VERBOSE,
)
_LEADING_COMMENTS = re.compile(rf"(?:\s+|{_COMMENT})*", re.DOTALL)
_PLSQL_START = re.compile(
    r"(?:DECLARE|BEGIN|CREATE\s+(?:OR\s+REPLACE\s+)?"
    r"(?:(?:NON)?EDITIONABLE\s+)?(?:PROCEDURE|FUNCTION|PACKAGE|TRIGGER|TYPE))\b",
    re.IGNORECASE,
)


def load_env(path: Path = ENV_FILE) -> dict[str, str]:
    """Đọc cấu hình cục bộ, giữ nguyên dấu gạch chéo trong đường dẫn Windows."""
    if not path.is_file():
        raise ValueError(f"Thiếu {path.name}. Sao chép .env.example và điền cấu hình.")
    values = {}
    for line in path.read_text(encoding="utf-8-sig").splitlines():
        line = line.strip()
        if line and not line.startswith("#") and "=" in line:
            key, value = line.split("=", 1)
            value = value.strip()
            if len(value) >= 2 and value[0] in "\"'" and value[0] == value[-1]:
                value = value[1:-1]
            values[key.strip()] = value
    return values


def _required(env: Mapping[str, str], key: str) -> str:
    value = env.get(key)
    if not value:
        raise ValueError(f".env thiếu {key}.")
    return value


def connect(
    *, admin: bool = False, env: Mapping[str, str] | None = None
) -> oracledb.Connection:
    """Mở kết nối thin. Mặc định dùng tài khoản ứng dụng."""
    if env is None:
        env = load_env()
    prefix = "ORACLE_ADMIN" if admin else "ORACLE_APP"
    user = _required(env, f"{prefix}_USER")
    password = _required(env, f"{prefix}_PASSWORD")
    mode = oracledb.AUTH_MODE_DEFAULT
    if admin and user.upper() == "SYS":
        mode = oracledb.AUTH_MODE_SYSDBA
    connection = oracledb.connect(
        user=user,
        password=password,
        dsn=_required(env, "ORACLE_DSN"),
        mode=mode,
        tcp_connect_timeout=5,
    )
    connection.call_timeout = 30 * 60 * 1000
    return connection


def number_as_decimal(cursor: oracledb.Cursor, metadata: oracledb.FetchInfo):
    """Đọc Oracle NUMBER mà không làm tròn qua float."""
    if metadata.type_code == oracledb.DB_TYPE_NUMBER:
        return cursor.var(Decimal, arraysize=cursor.arraysize)
    return None


def split_sql(script: str) -> Iterator[str]:
    """Tách câu SQL theo dấu chấm phẩy và khối PL/SQL theo dòng chỉ có /."""
    start = 0
    body = _LEADING_COMMENTS.match(script, start).end()
    plsql = bool(_PLSQL_START.match(script, body))
    for token in _SCRIPT_TOKEN.finditer(script):
        if token.lastgroup == "semicolon" and plsql:
            continue
        if token.lastgroup not in ("slash", "semicolon"):
            continue
        if body < token.start():
            yield script[start:token.start()].strip()
        start = token.end()
        body = _LEADING_COMMENTS.match(script, start).end()
        plsql = bool(_PLSQL_START.match(script, body))
    if body < len(script):
        if plsql:
            raise ValueError("Khối PL/SQL phải kết thúc bằng dòng chỉ có /.")
        yield script[start:].strip()


def run_script(
    connection: oracledb.Connection,
    path: Path,
    *,
    parameters: Mapping[str, str] | None = None,
) -> int:
    """Chạy một file UTF-8 và trả về số câu lệnh. Caller quản lý giao dịch DML."""
    statements = list(split_sql(path.read_text(encoding="utf-8-sig")))
    parameters = {name.upper(): value for name, value in (parameters or {}).items()}
    with connection.cursor() as cursor:
        for statement in statements:
            if parameters:
                cursor.prepare(statement)
                binds = {name: parameters[name] for name in cursor.bindnames()}
                cursor.execute(None, binds)
            else:
                cursor.execute(statement)
    return len(statements)


def setup() -> None:
    """Tạo schema ứng dụng và thư mục Oracle rồi thử kết nối ứng dụng."""
    env = load_env()
    if _required(env, "ORACLE_APP_USER").upper() != "CREDIT_APP":
        raise ValueError("ORACLE_APP_USER phải là CREDIT_APP.")
    password = _required(env, "ORACLE_APP_PASSWORD")
    data_dir = Path(_required(env, "DATA_DIR_ABS"))
    if not data_dir.is_absolute() or not data_dir.is_dir():
        raise ValueError("DATA_DIR_ABS phải là đường dẫn tuyệt đối tới thư mục mẫu hiện có.")

    scripts = (
        ("01_create_app_user.sql", {"app_password": password}),
        ("02_directory.sql", {"data_dir": str(data_dir.resolve())}),
    )
    with connect(admin=True, env=env) as connection:
        for name, parameters in scripts:
            print(f"Running {name}", flush=True)
            try:
                run_script(connection, ADMIN_SQL / name, parameters=parameters)
            except oracledb.Error as exc:
                raise ValueError(f"{name}: {exc}") from exc
    with connect(env=env) as connection:
        print(f"Connected as {connection.username}.")


def main() -> int:
    parser = argparse.ArgumentParser(description="Set up the Oracle schema or check the connection.")
    parser.add_argument("command", choices=("setup", "ping"))
    args = parser.parse_args()
    try:
        if args.command == "setup":
            setup()
        else:
            with connect() as connection, connection.cursor() as cursor:
                cursor.execute("SELECT USER, SYS_CONTEXT('USERENV', 'CON_NAME') FROM dual")
                user, pdb = cursor.fetchone()
                print(f"{user} @ {pdb} (thin)")
    except (OSError, ValueError, oracledb.Error) as exc:
        parser.exit(1, f"{exc}\n")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

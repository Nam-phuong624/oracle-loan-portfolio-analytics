from unittest.mock import MagicMock, call

import pytest

from credit_sql.db import load_env, run_script, split_sql


def test_load_env_preserves_windows_path_and_password_characters(tmp_path):
    path = tmp_path / ".env"
    path.write_text(
        '# Cấu hình\nDATA_DIR_ABS="E:\\Kho dữ liệu\\sample"\n'
        "ORACLE_APP_PASSWORD='pass=with#markers'\n",
        encoding="utf-8-sig",
    )

    assert load_env(path) == {
        "DATA_DIR_ABS": r"E:\Kho dữ liệu\sample",
        "ORACLE_APP_PASSWORD": "pass=with#markers",
    }


def test_split_sql_handles_literals_comments_and_plsql():
    script = """-- Chú thích chứa ;
SELECT ';' FROM dual; SELECT q'[a';b
/
c]' FROM dual;
/* Khối có ;
/
*/
CREATE OR REPLACE PROCEDURE demo AS
BEGIN
    NULL;
END;
/
BEGIN
    NULL;
END;
/
SELECT 1 / 2 FROM dual
-- Chú thích cuối
"""

    statements = list(split_sql(script))

    assert len(statements) == 5
    assert statements[0].endswith("SELECT ';' FROM dual")
    assert statements[1] == "SELECT q'[a';b\n/\nc]' FROM dual"
    assert statements[2].endswith("PROCEDURE demo AS\nBEGIN\n    NULL;\nEND;")
    assert statements[3] == "BEGIN\n    NULL;\nEND;"
    assert statements[4].startswith("SELECT 1 / 2 FROM dual")


def test_split_sql_requires_plsql_terminator():
    with pytest.raises(ValueError, match="PL/SQL"):
        list(split_sql("BEGIN\n    NULL;\nEND;\n"))


def test_run_script_binds_only_parameters_declared_in_each_statement(tmp_path):
    script = tmp_path / "setup.sql"
    block = "BEGIN\n    check_path(:data_dir);\nEND;"
    query = "SELECT 1 FROM dual"
    script.write_text(f"{block}\n/\n{query};\n", encoding="utf-8")
    connection = MagicMock()
    cursor = connection.cursor.return_value.__enter__.return_value
    cursor.bindnames.side_effect = [["DATA_DIR"], []]

    count = run_script(connection, script, parameters={"data_dir": r"E:\sample"})

    assert count == 2
    assert cursor.prepare.call_args_list == [call(block), call(query)]
    assert cursor.execute.call_args_list == [call(None, {"DATA_DIR": r"E:\sample"}), call(None, {})]
    connection.commit.assert_not_called()

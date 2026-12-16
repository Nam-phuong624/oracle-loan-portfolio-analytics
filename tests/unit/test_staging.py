from types import SimpleNamespace
from unittest.mock import MagicMock

import pytest

from credit_sql.staging import profile_table, source_files


def test_source_files_uses_all_origination_and_only_configured_performance(tmp_path):
    for name in (
        "sample_orig_2005.txt",
        "sample_orig_1999.txt",
        "sample_perf_2005.txt",
        "sample_perf_1999.txt",
        "readme.txt",
    ):
        (tmp_path / name).touch()

    orig, perf = source_files(tmp_path, [2005])

    assert list(orig) == [1999, 2005]
    assert perf == {2005: tmp_path / "sample_perf_2005.txt"}


def test_source_files_reports_missing_performance(tmp_path):
    (tmp_path / "sample_orig_2005.txt").touch()

    with pytest.raises(ValueError, match=r"sample_perf_2005\.txt"):
        source_files(tmp_path, [2005])


def test_source_files_validates_origination_filenames(tmp_path):
    (tmp_path / "sample_orig_05.txt").touch()

    with pytest.raises(ValueError, match=r"sample_orig_05\.txt"):
        source_files(tmp_path, [2005])


def test_profile_combines_counts_with_a_weighted_null_rate(tmp_path):
    files = {year: tmp_path / f"sample_perf_{year}.txt" for year in (2005, 2006)}
    cursor = MagicMock()
    cursor.description = [
        SimpleNamespace(name=name)
        for name in ("ROW_COUNT", "DELINQ_CODE", "SENTINEL_DELINQ_CODE_RA", "SENTINEL_DELINQ_CODE_XX")
    ]
    cursor.fetchone.side_effect = [(2, 1, 1, 0), (6, 1, 1, 3)]

    result = profile_table(cursor, "04_profile_perf.sql", files)

    assert result == {
        "rows": 8,
        "rows_by_vintage": {2005: 2, 2006: 6},
        "nulls": {"DELINQ_CODE": {"count": 2, "rate": 0.25}},
        "sentinels": {"DELINQ_CODE": {"RA": 2, "XX": 3}},
    }
    assert [call.kwargs["filename"] for call in cursor.execute.call_args_list] == [
        "sample_perf_2005.txt",
        "sample_perf_2006.txt",
    ]


def test_profile_marks_null_rate_undefined_for_empty_file(tmp_path):
    cursor = MagicMock()
    cursor.description = [
        SimpleNamespace(name=name) for name in ("ROW_COUNT", "DELINQ_CODE")
    ]
    cursor.fetchone.return_value = (0, 0)

    result = profile_table(cursor, "04_profile_perf.sql", {2005: tmp_path / "sample_perf_2005.txt"})

    assert result["rows_by_vintage"] == {2005: 0}
    assert result["nulls"] == {"DELINQ_CODE": {"count": 0, "rate": None}}

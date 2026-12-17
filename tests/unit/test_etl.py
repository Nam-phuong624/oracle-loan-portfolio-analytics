from datetime import datetime
from uuid import uuid4

import oracledb
import pytest

from credit_sql.db import connect
from credit_sql.etl import load_plan


TEST_VINTAGE = 9979
TEST_LOAN = "TEST-ETL-979"
ERROR_TAG_PREFIX = f"{TEST_VINTAGE}:test:{uuid4().hex}:"


@pytest.fixture
def cursor():
    with connect() as connection, connection.cursor() as cursor:
        try:
            yield cursor
        finally:
            connection.rollback()
            for table in ("err$_loan", "err$_loan_month"):
                cursor.execute(
                    f"DELETE FROM {table} WHERE ora_err_tag$ LIKE :tag",
                    tag=ERROR_TAG_PREFIX + "%",
                )
            connection.commit()


def test_load_plan_uses_registered_origination_and_configured_performance():
    assert load_plan([2004, 2005], [2005], [2005], None) == ([2004, 2005], [2005])
    assert load_plan([2004, 2005], [2005], [2005], 2004) == ([2004], [])
    assert load_plan([2004, 2005], [2005], [2005], 2005) == ([2005], [2005])
    with pytest.raises(ValueError, match="không khớp"):
        load_plan([2004, 2005], [2004, 2005], [2005], None)
    with pytest.raises(ValueError, match="không có"):
        load_plan([2004, 2005], [2005], [2005], 2017)


def seed_orig(cursor):
    cursor.execute(
        """INSERT INTO etl_orig_input (
               source_row, loan_seq_no, first_payment_date, orig_upb, orig_rate,
               credit_score, orig_ltv, orig_dti, mi_pct, num_units, num_borrowers,
               property_valuation_method, vantagescore_4, property_state, postal_code, seller_name
           ) VALUES (
               1, :loan, '200501', '150000.25', '5.125', '9999', '999', '999',
               '999', '99', '99', '7', '9999', 'CA', '000', 'Test ETL Seller'
           )""",
        loan=TEST_LOAN,
    )
    loaded = cursor.var(oracledb.DB_TYPE_NUMBER)
    cursor.callproc("pkg_etl.apply_orig", [TEST_VINTAGE, ERROR_TAG_PREFIX + "orig", loaded])
    assert loaded.getvalue() == 1
    return cursor.execute("SELECT loan_id FROM loan WHERE loan_seq_no = :loan", loan=TEST_LOAN).fetchone()[0]


def test_orig_merges_with_stable_id_and_converts_missing_values(cursor):
    loan_id = seed_orig(cursor)
    cursor.execute("UPDATE etl_orig_input SET orig_upb = '149000.50'")
    loaded = cursor.var(oracledb.DB_TYPE_NUMBER)
    cursor.callproc("pkg_etl.apply_orig", [TEST_VINTAGE, ERROR_TAG_PREFIX + "orig", loaded])
    assert loaded.getvalue() == 1
    cursor.execute(
        """SELECT loan_id, vintage_year, first_payment_date, orig_upb, orig_rate,
                  credit_score, orig_ltv, orig_dti, mi_pct, num_units, num_borrowers,
                  property_valuation_method, vantagescore_4, postal_code, seller_name
           FROM loan JOIN ref_seller USING (seller_id)
           WHERE loan_seq_no = :loan""",
        loan=TEST_LOAN,
    )
    assert cursor.fetchall() == [
        (loan_id, TEST_VINTAGE, datetime(2005, 1, 1), 149000.50, 5.125,
         None, None, None, None, None, None, None, None, None, "Test ETL Seller")
    ]


def test_perf_logs_rejects_and_replaces_months_and_loss(cursor):
    loan_id = seed_orig(cursor)
    cursor.executemany(
        """INSERT INTO etl_perf_input (
               source_row, loan_seq_no, reporting_period, current_upb, delinq_code, eltv,
               zero_balance_code, zero_balance_date, removal_upb, actual_loss, servicer_name
           ) VALUES (:1, :2, :3, :4, :5, :6, :7, :8, :9, :10, :11)""",
        [
            (1, TEST_LOAN, "200501", "100.25", "01", "999", None, None, None, None, "Test ETL Servicer"),
            (2, TEST_LOAN, "200502", "50", "XX", None, None, None, None, None, None),
            (3, TEST_LOAN, "200503", "0", "RA", "85", "09", "200503", "70.25", "-12.75", None),
            (4, TEST_LOAN, "200504", "-1", "00", None, None, None, None, None, None),
            (5, "NO-ETL-LOAN", "200505", "50", "00", None, None, None, None, None, None),
        ],
    )
    loaded = cursor.var(oracledb.DB_TYPE_NUMBER)
    cursor.callproc("pkg_etl.apply_perf", [TEST_VINTAGE, ERROR_TAG_PREFIX + "first", loaded])
    assert loaded.getvalue() == 3
    cursor.execute(
        """SELECT period, current_upb, delinq_code, delinq_months, eltv, servicer_name
           FROM loan_month LEFT JOIN ref_servicer USING (servicer_id)
           WHERE loan_id = :loan_id ORDER BY period""",
        loan_id=loan_id,
    )
    assert cursor.fetchall() == [
        (datetime(2005, 1, 1), 100.25, "01", 1, None, "Test ETL Servicer"),
        (datetime(2005, 2, 1), 50, "XX", None, None, None),
        (datetime(2005, 3, 1), 0, "RA", None, 85, None),
    ]
    assert cursor.execute(
        """SELECT zero_balance_date, removal_upb, actual_loss FROM loan_termination
           JOIN loan_loss USING (loan_id) WHERE loan_id = :loan_id""",
        loan_id=loan_id,
    ).fetchone() == (datetime(2005, 3, 1), 70.25, -12.75)

    cursor.execute("UPDATE etl_perf_input SET zero_balance_code = '01' WHERE source_row = 3")
    for attempt in ("retry", "last"):
        cursor.callproc("pkg_etl.apply_perf", [TEST_VINTAGE, ERROR_TAG_PREFIX + attempt, loaded])
        assert loaded.getvalue() == 3
    assert cursor.execute(
        "SELECT ora_err_number$ FROM err$_loan_month WHERE ora_err_tag$ = :tag ORDER BY 1",
        tag=ERROR_TAG_PREFIX + "last",
    ).fetchall() == [(1400,), (2290,)]
    assert cursor.execute(
        "SELECT zero_balance_code FROM loan_termination WHERE loan_id = :loan_id", loan_id=loan_id,
    ).fetchall() == [("01",)]
    assert cursor.execute(
        "SELECT COUNT(*) FROM loan_loss WHERE loan_id = :loan_id", loan_id=loan_id,
    ).fetchone() == (0,)
    cursor.execute("DELETE FROM etl_perf_input")
    with pytest.raises(oracledb.DatabaseError, match="ORA-20033"):
        cursor.callproc("pkg_etl.apply_perf", [TEST_VINTAGE, ERROR_TAG_PREFIX + "empty", loaded])
    assert cursor.execute(
        "SELECT COUNT(*) FROM loan_month WHERE loan_id = :loan_id", loan_id=loan_id,
    ).fetchone() == (3,)

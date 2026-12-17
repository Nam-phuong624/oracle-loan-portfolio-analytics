from uuid import uuid4

import oracledb
import pytest

from credit_sql.db import connect


@pytest.fixture
def cursor():
    with connect() as connection, connection.cursor() as cursor:
        try:
            yield cursor
        finally:
            connection.rollback()


def add_loan(cursor, first_pay="2005-01-01", maturity="2035-01-01", ltv=80, cltv=90):
    loan_id = cursor.var(oracledb.DB_TYPE_NUMBER)
    cursor.execute(
        """INSERT INTO loan (
               loan_seq_no, vintage_year, orig_upb, first_payment_date, maturity_date, orig_ltv, orig_cltv
           ) VALUES (
               :seq_no, 9978, 10000, TO_DATE(:first_pay, 'YYYY-MM-DD'),
               TO_DATE(:maturity, 'YYYY-MM-DD'), :ltv, :cltv
           ) RETURNING loan_id INTO :loan_id""",
        seq_no="DQ" + uuid4().hex[:10],
        first_pay=first_pay,
        maturity=maturity,
        ltv=ltv,
        cltv=cltv,
        loan_id=loan_id,
    )
    return loan_id.getvalue()[0]


def add_months(cursor, loan_id, months):
    cursor.executemany(
        """INSERT INTO loan_month (
               loan_id, period, current_upb, delinq_code, loan_age, last_paid_installment_date,
               interest_bearing_upb, non_interest_bearing_upb, mod_flag, payment_deferral_flag
           ) VALUES (
               :1, TO_DATE(:2, 'YYYY-MM-DD'), :3, :4, :5, TO_DATE(:6, 'YYYY-MM-DD'),
               :7, :8, :9, :10
           )""",
        [(loan_id, *month) for month in months],
    )


def add_termination(cursor, loan_id, code, period):
    cursor.execute(
        """INSERT INTO loan_termination (loan_id, zero_balance_code, zero_balance_date)
           VALUES (:loan_id, :code, TO_DATE(:period, 'YYYY-MM-DD'))""",
        loan_id=loan_id,
        code=code,
        period=period,
    )


def failures(cursor, rule_id, loan_id):
    return cursor.callfunc("pkg_dq.check_loan", oracledb.DB_TYPE_NUMBER, [rule_id, loan_id])


def test_clean_timeline_and_valid_loss_have_no_flags(cursor):
    loan_id = add_loan(cursor, ltv=80, cltv=None)
    add_months(cursor, loan_id, [
        ("2005-01-01", 10000, "00", 0, "2005-01-01", None, 0, None, None),
        ("2005-02-01", 11000, "01", 1, "2005-02-01", 11000, 0, None, None),
        ("2005-03-01", 14000, "XX", 2, None, 14000, 0, "Y", None),
        ("2005-04-01", 17000, "RA", None, "2005-02-01", 17000, 0, None, "C"),
        ("2005-05-01", 0, "08", 4, "2005-05-01", 0, 0, None, None),
    ])
    add_termination(cursor, loan_id, "09", "2005-05-01")
    cursor.execute("INSERT INTO loan_loss (loan_id, actual_loss) VALUES (:id, -200)", id=loan_id)

    rules = cursor.execute("SELECT rule_id FROM dq_rule").fetchall()
    assert len(rules) >= 15
    assert {rule: failures(cursor, rule, loan_id) for (rule,) in rules} == dict.fromkeys(
        (rule for (rule,) in rules), 0
    )


def test_timeline_flags_bad_transitions_and_balances(cursor):
    loan_id = add_loan(cursor, first_pay="2005-02-01", maturity="2005-01-01", ltv=95, cltv=90)
    add_months(cursor, loan_id, [
        ("2005-01-01", 10000, "00", 0, "2005-01-01", 10000, 0, None, None),
        ("2005-02-01", 12050, "03", 1, "2004-12-01", 12050, 0, None, None),
        ("2005-04-01", 15000, "06", 3, "2005-05-01", 14999.99, 0, None, None),
        ("2005-05-01", 19000, "XX", 3, "2005-05-01", 19002, -1, "Y", None),
        ("2005-06-01", 23000, "RA", 5, None, None, 0, None, "C"),
        ("2005-07-01", 23000, "06", 6, "2005-06-01", None, 0, None, None),
        ("2005-08-01", 24000, "07", 7, "2005-08-01", 24000, 0, None, None),
    ])
    add_termination(cursor, loan_id, "01", "2005-07-01")

    expected = {
        "MONTH_GAP": 1,
        "UPB_GROWTH": 1,
        "DELINQ_JUMP": 1,
        "LOAN_AGE_STEP": 2,
        "LAST_PAID_REGRESSION": 1,
        "MONTH_AFTER_TERMINATION": 1,
        "MATURITY_BEFORE_FIRST_PAY": 1,
        "LTV_ABOVE_CLTV": 1,
        "LAST_PAID_AFTER_PERIOD": 1,
        "UPB_COMPONENT_MISMATCH": 1,
        "UPB_COMPONENT_NEGATIVE": 1,
        "PAID_WITH_UPB": 1,
        "LOSS_RECORD_MISSING": 0,
    }
    assert {rule: failures(cursor, rule, loan_id) for rule in expected} == expected


def test_eligible_termination_requires_a_loss_record(cursor):
    loan_id = add_loan(cursor, first_pay="2005-02-01")
    add_termination(cursor, loan_id, "03", "2005-01-01")
    assert failures(cursor, "LOSS_RECORD_MISSING", loan_id) == 1
    assert failures(cursor, "TERMINATION_BEFORE_FIRST_PAY", loan_id) == 1
    cursor.execute("INSERT INTO loan_loss (loan_id) VALUES (:id)", id=loan_id)
    assert failures(cursor, "LOSS_RECORD_MISSING", loan_id) == 0
    assert failures(cursor, "LOSS_WRONG_CODE", loan_id) == 0


def test_run_all_writes_zero_counts_and_removes_partial_results_on_error(cursor):
    # Giới hạn truy vấn của lần kiểm thử vào DUAL, các thay đổi được rollback sau test.
    marker = uuid4().hex
    cursor.execute(
        """UPDATE dq_rule SET rule_name = :marker,
               check_sql = 'SELECT COUNT(*) FROM dual WHERE :loan_id IS NOT NULL'""",
        marker=marker,
    )
    rule_count = cursor.rowcount
    assert rule_count >= 15
    cursor.execute(
        """UPDATE dq_rule SET check_sql = 'SELECT COUNT(*) FROM dual WHERE :loan_id IS NULL'
           WHERE rule_id = 'DELINQ_JUMP'"""
    )
    run_id = cursor.var(oracledb.DB_TYPE_NUMBER)
    cursor.callproc("pkg_dq.run_all", [run_id])
    assert cursor.execute(
        """SELECT COUNT(*), SUM(failed_rows), MIN(failed_rows)
           FROM dq_result WHERE run_id = :id AND rule_name = :marker""",
        id=run_id.getvalue(),
        marker=marker,
    ).fetchone() == (rule_count, 1, 0)

    cursor.execute(
        """UPDATE dq_rule SET check_sql = 'SELECT -1 FROM dual WHERE :loan_id IS NULL'
           WHERE rule_id = 'UPB_GROWTH'"""
    )
    error_message = cursor.var(oracledb.DB_TYPE_VARCHAR, size=2000)
    cursor.execute(
        """BEGIN
               pkg_dq.run_all;
           EXCEPTION WHEN OTHERS THEN
               :error_message := SQLERRM;
           END;""",
        error_message=error_message,
    )
    assert "ORA-20041: Quy tắc UPB_GROWTH" in error_message.getvalue()
    assert cursor.execute(
        "SELECT COUNT(*) FROM dq_result WHERE rule_name = :marker", marker=marker
    ).fetchone() == (rule_count,)

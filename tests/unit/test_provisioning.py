from datetime import datetime
from uuid import uuid4

import oracledb
import pytest

from credit_sql.db import connect


PERIOD = datetime(1998, 6, 1)


@pytest.fixture
def cursor():
    with connect() as connection, connection.cursor() as cursor:
        cursor.executemany(
            """UPDATE stress_scenario SET roll_from = :1, roll_through = :2
               WHERE scenario_code = :3""",
            [
                (datetime(1996, 1, 1), datetime(1996, 2, 1), "BASE"),
                (datetime(1996, 3, 1), datetime(1996, 3, 1), "ADVERSE"),
                (datetime(1996, 4, 1), datetime(1996, 4, 1), "SEVERE"),
            ],
        )
        cursor.executemany(
            """INSERT INTO mart_roll_rate (period, from_bucket, to_bucket, loan_count, rate)
               VALUES (:1, :2, :3, :4, :5)""",
            [
                (datetime(1996, 1, 1), "CUR", "CUR", 2, 0.5),
                (datetime(1996, 1, 1), "CUR", "PAID", 1, 0.25),
                (datetime(1996, 1, 1), "CUR", "D30", 1, 0.25),
                (datetime(1996, 2, 1), "CUR", "CUR", 2, 1 / 3),
                (datetime(1996, 2, 1), "CUR", "OTHER", 2, 1 / 3),
                (datetime(1996, 2, 1), "CUR", "D30", 2, 1 / 3),
                (datetime(1996, 2, 1), "D30", "D60", 1, 1),
                (datetime(1996, 2, 1), "D60", "D90", 1, 0.5),
                (datetime(1996, 2, 1), "D60", "PAID", 1, 0.5),
                (datetime(1996, 3, 1), "CUR", "LOSS", 1, 0.5),
                (datetime(1996, 3, 1), "CUR", "PAID", 1, 0.5),
                (datetime(1996, 3, 1), "D30", "D120P", 1, 1),
                (datetime(1996, 3, 1), "D60", "D90", 1, 1),
                (datetime(1996, 4, 1), "CUR", "D90", 1, 1),
                (datetime(1996, 4, 1), "D30", "LOSS", 1, 1),
                (datetime(1996, 4, 1), "D60", "D120P", 1, 1),
            ],
        )
        try:
            yield cursor
        finally:
            connection.rollback()


def add_loan(cursor, vintage):
    loan_id = cursor.var(oracledb.DB_TYPE_NUMBER)
    cursor.execute(
        """INSERT INTO loan (loan_seq_no, vintage_year, orig_upb)
           VALUES (:seq_no, :vintage, 10000) RETURNING loan_id INTO :loan_id""",
        seq_no="PR" + uuid4().hex[:10], vintage=vintage, loan_id=loan_id,
    )
    return loan_id.getvalue()[0]


def add_exposure(cursor, code, vintage=9950, upb=1000):
    loan_id = add_loan(cursor, vintage)
    cursor.execute(
        """INSERT INTO loan_month (loan_id, period, current_upb, delinq_code)
           VALUES (:id, :period, :upb, :code)""",
        id=loan_id, period=PERIOD, upb=upb, code=code,
    )
    return loan_id


def terminate(cursor, loan_id, period, code, removal_upb=None):
    cursor.execute(
        """INSERT INTO loan_termination (loan_id, zero_balance_date, zero_balance_code, removal_upb)
           VALUES (:id, :period, :code, :upb)""",
        id=loan_id, period=period, code=code, upb=removal_upb,
    )


def add_loss(cursor, vintage, loss, removal_upb, period=PERIOD):
    loan_id = add_loan(cursor, vintage)
    terminate(cursor, loan_id, period, "09", removal_upb)
    cursor.execute("INSERT INTO loan_loss (loan_id, actual_loss) VALUES (:id, :loss)", id=loan_id, loss=loss)
    return loan_id


def result_rows(cursor):
    return cursor.execute(
        """SELECT loan_id, scenario_code, stage, pd_12m, lgd, ead, ecl
           FROM ecl_loan WHERE period = :period ORDER BY loan_id, scenario_code""",
        period=PERIOD,
    ).fetchall()


def test_pd_matrix_stages_and_coverage(cursor):
    add_loss(cursor, 9950, 300, 1000)
    loans = {code: add_exposure(cursor, code, upb=1111.23) for code in ("00", "01", "02", "03", "RA", "XX")}
    add_exposure(cursor, "00", upb=0)
    closed = add_exposure(cursor, "00")
    terminate(cursor, closed, PERIOD, "01")
    terminate(cursor, loans["00"], datetime(1998, 7, 1), "01")

    cursor.callproc("pkg_provision.refresh_period", [PERIOD])
    results = {(loan, scenario): (stage, pd, lgd, ead, ecl) for loan, scenario, stage, pd, lgd, ead, ecl in result_rows(cursor)}
    base_cur = 0.3 * 0.5 * (1 - 0.4**10) / (1 - 0.4)
    stages = {"00": 1, "01": 2, "02": 2, "03": 3, "RA": 3, "XX": 1}
    assert len(results) == len(loans) * 3
    for code, loan in loans.items():
        for scenario, cur_pd, past_due_pd in [("BASE", base_cur, 0.5), ("ADVERSE", 0.5, 1), ("SEVERE", 1, 1)]:
            stage = stages[code]
            pd = (cur_pd, past_due_pd, 1)[stage - 1]
            assert results[loan, scenario] == pytest.approx((stage, pd, 0.3, 1111.23, round(pd * 0.3 * 1111.23, 2)))


def test_lgd_weighting_fallback_and_bounds(cursor):
    add_loss(cursor, 9950, 200, 1000)
    add_loss(cursor, 9950, 600, 2000)
    add_loss(cursor, 9950, 500, 100, period=datetime(1998, 7, 1))
    add_loss(cursor, 9952, 400, 100)
    add_loss(cursor, 9953, -40, 100)
    expected = {
        add_exposure(cursor, "03", 9950): 800 / 3000,
        add_exposure(cursor, "03", 9951): 1160 / 3200,
        add_exposure(cursor, "03", 9952): 2,
        add_exposure(cursor, "03", 9953): 0,
    }

    cursor.callproc("pkg_provision.refresh_period", [PERIOD])
    actual = result_rows(cursor)
    assert len(actual) == len(expected) * 3
    for loan, _, _, _, lgd, _, _ in actual:
        assert lgd == pytest.approx(expected[loan])


def test_refresh_is_repeatable_and_rolls_back_failed_replacement(cursor):
    sample = add_loss(cursor, 9950, 300, 1000)
    loan = add_exposure(cursor, "03")
    cursor.callproc("pkg_provision.refresh_period", [PERIOD])
    initial = result_rows(cursor)
    cursor.callproc("pkg_provision.refresh_period", [PERIOD])
    assert result_rows(cursor) == initial

    cursor.execute("DELETE FROM loan_loss WHERE loan_id = :id", id=sample)
    with pytest.raises(oracledb.DatabaseError, match="ORA-01400"):
        cursor.callproc("pkg_provision.refresh_period", [PERIOD])
    assert result_rows(cursor) == initial
    cursor.execute(
        "UPDATE loan_month SET current_upb = 0 WHERE loan_id = :id AND period = :period",
        id=loan, period=PERIOD,
    )
    cursor.callproc("pkg_provision.refresh_period", [PERIOD])
    assert result_rows(cursor) == []


def test_rejects_invalid_period_and_incomplete_matrix(cursor):
    for period in (None, datetime(1998, 6, 2), datetime(1998, 6, 1, 1)):
        with pytest.raises(oracledb.DatabaseError, match="ORA-20081"):
            cursor.callproc("pkg_provision.refresh_period", [period])
    cursor.execute("DELETE FROM mart_roll_rate WHERE period = DATE '1996-04-01' AND from_bucket = 'D60'")
    with pytest.raises(oracledb.DatabaseError, match="ORA-20082.*SEVERE"):
        cursor.callproc("pkg_provision.refresh_period", [PERIOD])

from datetime import datetime
from uuid import uuid4

import oracledb
import pytest

from credit_sql.db import connect


PERIOD = datetime(1998, 2, 1)


@pytest.fixture
def cursor():
    with connect() as connection, connection.cursor() as cursor:
        try:
            yield cursor
        finally:
            connection.rollback()


def add_loan(cursor, vintage=1999):
    loan_id = cursor.var(oracledb.DB_TYPE_NUMBER)
    cursor.execute(
        """INSERT INTO loan (loan_seq_no, vintage_year, orig_upb)
           VALUES (:seq_no, :vintage, 10000) RETURNING loan_id INTO :loan_id""",
        seq_no="RP" + uuid4().hex[:10], vintage=vintage, loan_id=loan_id,
    )
    return loan_id.getvalue()[0]


def test_daily_calendar_covers_the_full_year_of_a_roll_period(cursor):
    cursor.execute(
        """INSERT INTO mart_roll_rate (period, from_bucket, to_bucket, loan_count, rate)
           VALUES (DATE '1996-02-01', 'CUR', 'CUR', 1, 1)"""
    )
    assert cursor.execute(
        """SELECT COUNT(*), COUNT(DISTINCT calendar_date), MIN(calendar_date), MAX(calendar_date)
           FROM rpt_dim_date WHERE calendar_year = 1996"""
    ).fetchone() == (366, 366, datetime(1996, 1, 1), datetime(1996, 12, 31))
    assert cursor.execute(
        """SELECT month_number, month_start FROM rpt_dim_date
           WHERE calendar_date = DATE '1996-02-29'"""
    ).fetchone() == (2, datetime(1996, 2, 1))


def test_portfolio_and_roll_keep_month_and_bucket_grain(cursor):
    cursor.executemany(
        """INSERT INTO mart_portfolio_month (period, bucket, loan_count, upb)
           VALUES (:1, :2, :3, :4)""",
        [(PERIOD, "CUR", 3, 300), (PERIOD, "D90", 1, 50)],
    )
    cursor.executemany(
        """INSERT INTO mart_roll_rate (period, from_bucket, to_bucket, loan_count, rate)
           VALUES (:1, :2, :3, :4, :5)""",
        [(PERIOD, "CUR", "CUR", 2, 2 / 3), (PERIOD, "CUR", "OTHER", 1, 1 / 3),
         (PERIOD, "D90", "CUR", 1, 1)],
    )
    assert cursor.execute(
        """SELECT d.calendar_date, p.bucket, p.loan_count, p.upb
           FROM rpt_fact_portfolio_month p JOIN rpt_dim_date d ON d.calendar_date = p.period
           WHERE p.period = :period ORDER BY p.bucket""",
        period=PERIOD,
    ).fetchall() == [(PERIOD, "CUR", 3, 300), (PERIOD, "D90", 1, 50)]
    assert cursor.execute(
        """SELECT from_bucket, to_bucket, loan_count FROM rpt_fact_roll_rate
           WHERE period = :period ORDER BY from_bucket, to_bucket""",
        period=PERIOD,
    ).fetchall() == [("CUR", "CUR", 2), ("CUR", "OTHER", 1), ("D90", "CUR", 1)]


def test_vintage_keeps_fixed_cohort_and_cumulative_counts_at_each_age(cursor):
    cursor.executemany(
        """INSERT INTO mart_vintage (vintage_year, loan_age, loans, cum_ever_d90, cum_rate)
           VALUES (9974, :1, 4, :2, :3)""",
        [(12, 1, 0.25), (24, 3, 0.75)],
    )
    assert cursor.execute(
        """SELECT loan_age, loans, cum_ever_d90 FROM rpt_fact_vintage
           WHERE vintage_year = 9974 ORDER BY loan_age"""
    ).fetchall() == [(12, 4, 1), (24, 4, 3)]


def test_loss_pairs_reported_amounts_at_termination_and_keeps_source_sign(cursor):
    for loss, upb, code in [(300, 1000, "09"), (-50, 400, "02"), (0, 100, "03"),
                            (None, 500, "09"), (20, 0, "09"), (20, None, "09")]:
        loan_id = add_loan(cursor, vintage=9973)
        cursor.execute(
            """INSERT INTO loan_termination (loan_id, zero_balance_date, zero_balance_code, removal_upb)
               VALUES (:id, :period, :code, :upb)""",
            id=loan_id, period=PERIOD, code=code, upb=upb,
        )
        cursor.execute("INSERT INTO loan_loss (loan_id, actual_loss) VALUES (:id, :loss)", id=loan_id, loss=loss)

    assert cursor.execute(
        """SELECT d.month_start, l.property_state, f.zero_balance_code, f.actual_loss, f.removal_upb
           FROM rpt_fact_loss f
           JOIN rpt_dim_loan l ON l.loan_id = f.loan_id
           JOIN rpt_dim_date d ON d.calendar_date = f.period
           WHERE l.vintage_year = 9973 ORDER BY f.zero_balance_code"""
    ).fetchall() == [(PERIOD, "UNKNOWN", "02", -50, 400), (PERIOD, "UNKNOWN", "03", 0, 100),
                     (PERIOD, "UNKNOWN", "09", 300, 1000)]


def test_ecl_relationships_preserve_scenario_and_period_without_multiplying_rows(cursor):
    loan_id = add_loan(cursor)
    cursor.executemany(
        """INSERT INTO ecl_loan (loan_id, period, scenario_code, stage, pd_12m, lgd, ead, ecl)
           VALUES (:1, :2, :3, :4, :5, 0.5, 100, :6)""",
        [(loan_id, PERIOD, "BASE", 1, 0.2, 10), (loan_id, PERIOD, "SEVERE", 1, 0.6, 30),
         (loan_id, datetime(1998, 3, 1), "BASE", 2, 0.4, 20)],
    )
    assert cursor.execute(
        """SELECT d.month_start, s.scenario_code, f.stage, f.pd_12m, f.lgd, f.ead, f.ecl
           FROM rpt_fact_ecl f
           JOIN rpt_dim_loan l ON l.loan_id = f.loan_id
           JOIN rpt_dim_date d ON d.calendar_date = f.period
           JOIN rpt_dim_scenario s ON s.scenario_code = f.scenario_code
           WHERE l.loan_id = :id ORDER BY d.month_start, s.scenario_order""",
        id=loan_id,
    ).fetchall() == [(PERIOD, "BASE", 1, 0.2, 0.5, 100, 10), (PERIOD, "SEVERE", 1, 0.6, 0.5, 100, 30),
                     (datetime(1998, 3, 1), "BASE", 2, 0.4, 0.5, 100, 20)]

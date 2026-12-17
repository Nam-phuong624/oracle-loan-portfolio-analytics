from datetime import datetime
from uuid import uuid4

import oracledb
import pytest

from credit_sql.db import connect
from credit_sql.marts import REPORT_QUERIES


@pytest.fixture
def cursor():
    with connect() as connection, connection.cursor() as cursor:
        try:
            yield cursor
        finally:
            connection.rollback()


def add_loan(cursor, vintage=9976):
    loan_id = cursor.var(oracledb.DB_TYPE_NUMBER)
    cursor.execute(
        """INSERT INTO loan (loan_seq_no, vintage_year, orig_upb)
           VALUES (:seq_no, :vintage, 10000) RETURNING loan_id INTO :loan_id""",
        seq_no="MT" + uuid4().hex[:10],
        vintage=vintage,
        loan_id=loan_id,
    )
    return loan_id.getvalue()[0]


def add_month(cursor, loan_id, period, code, *, upb=100, age=None, mod=None, deferral=None):
    cursor.execute(
        """INSERT INTO loan_month (
               loan_id, period, current_upb, delinq_code, loan_age, mod_flag, payment_deferral_flag
           ) VALUES (:id, TO_DATE(:period, 'YYYY-MM-DD'), :upb, :code, :age, :mod, :deferral)""",
        id=loan_id, period=period, upb=upb, code=code, age=age, mod=mod, deferral=deferral,
    )


def terminate(cursor, loan_id, period, code, removal_upb=None):
    cursor.execute(
        """INSERT INTO loan_termination (loan_id, zero_balance_date, zero_balance_code, removal_upb)
           VALUES (:id, TO_DATE(:period, 'YYYY-MM-DD'), :code, :amount)""",
        id=loan_id, period=period, code=code, amount=removal_upb,
    )


def test_refresh_month_counts_and_uses_exact_next_month(cursor):
    jan, feb, mar = "1998-01-01", "1998-02-01", "1998-03-01"
    current, gap, paid, loss, reo, other, unknown, cure, absent, zero = [
        add_loan(cursor) for _ in range(10)
    ]
    for loan, code, upb in [
        (current, "00", 100), (gap, "00", 120), (paid, "01", 200), (loss, "02", 300),
        (reo, "RA", 400), (other, "03", 500), (unknown, "XX", 600), (cure, "03", 700),
        (absent, "00", 800), (zero, "02", 0),
    ]:
        add_month(cursor, loan, jan, code, upb=upb)
    for loan, code in [
        (current, "01"), (paid, "RA"), (loss, "00"), (reo, "XX"), (cure, "00"), (zero, "03"),
    ]:
        add_month(cursor, loan, feb, code)
    add_month(cursor, gap, mar, "03")
    terminate(cursor, paid, feb, "16")
    terminate(cursor, loss, feb, "09")
    terminate(cursor, other, jan, "96")
    terminate(cursor, absent, feb, "02")

    period = datetime.fromisoformat(jan)
    cursor.callproc("pkg_marts.refresh_month", [period])
    cursor.callproc("pkg_marts.refresh_month", [period])

    portfolio = {
        bucket: (loans, upb)
        for bucket, loans, upb in cursor.execute(
            "SELECT bucket, loan_count, upb FROM mart_portfolio_month WHERE period = :p", p=period,
        )
    }
    assert portfolio == {
        "CUR": (3, 1020), "D30": (1, 200), "D60": (2, 300),
        "D90": (1, 700), "D120P": (1, 400), "OTHER": (2, 1100),
    }
    roll = {
        (source, target): (loans, rate)
        for source, target, loans, rate in cursor.execute(
            "SELECT from_bucket, to_bucket, loan_count, rate FROM mart_roll_rate WHERE period = :p",
            p=period,
        )
    }
    expected = {
        ("CUR", "D30"): (1, 1 / 3), ("CUR", "OTHER"): (2, 2 / 3),
        ("D30", "PAID"): (1, 1), ("D60", "LOSS"): (1, 0.5), ("D60", "D90"): (1, 0.5),
        ("D90", "CUR"): (1, 1), ("D120P", "OTHER"): (1, 1),
    }
    assert roll.keys() == expected.keys()
    for transition, (loans, rate) in expected.items():
        assert roll[transition] == pytest.approx((loans, rate))


def test_refresh_month_requires_a_month_start(cursor):
    for period in (None, datetime(1998, 1, 2)):
        with pytest.raises(oracledb.DatabaseError, match="ORA-20061"):
            cursor.callproc("pkg_marts.refresh_month", [period])


def test_vintage_uses_first_valid_age_at_d90_or_reo(cursor):
    loan = add_loan(cursor)
    closed = add_loan(cursor)
    for period, code, age in [
        ("1997-01-01", "03", -1), ("1997-02-01", "XX", 0), ("1997-03-01", "RA", 1),
        ("1997-04-01", "00", 2), ("1997-06-01", "03", 4),
    ]:
        add_month(cursor, loan, period, code, age=age)
    add_month(cursor, closed, "1997-02-01", "03", age=0)
    terminate(cursor, closed, "1997-02-01", "02")

    assert cursor.execute(
        """SELECT loan_id, last_age, first_d90_age
           FROM V_VINTAGE_LOAN WHERE loan_id IN (:a, :b) ORDER BY loan_id""",
        a=loan, b=closed,
    ).fetchall() == [(loan, 4, 1), (closed, 0, None)]


def test_loss_severity_uses_paired_amounts_and_signed_losses(cursor):
    vintage = 9977
    for actual_loss, removal_upb in [(450, 1000), (-150, 2000), (None, 4000), (200, 0), (300, None)]:
        loan = add_loan(cursor, vintage=vintage)
        terminate(cursor, loan, "1997-01-01", "09", removal_upb=removal_upb)
        cursor.execute("INSERT INTO loan_loss (loan_id, actual_loss) VALUES (:id, :loss)", id=loan, loss=actual_loss)

    assert cursor.execute(
        """SELECT loans, net_loss, removal_upb, severity FROM V_MART_LOSS_SEVERITY
           WHERE segment_type = 'VINTAGE' AND segment_value = :vintage""",
        vintage=str(vintage),
    ).fetchone() == (2, 300, 3000, 0.1)


def test_workout_observes_first_treatment_and_followup(cursor):
    both, paid, gap, late, loss, historical, unknown = [add_loan(cursor) for _ in range(7)]
    basetime = "1997-01-01"
    add_month(cursor, both, "1996-12-01", "00", mod="P", deferral="P")
    add_month(cursor, both, basetime, "00", mod="Y", deferral="C")
    add_month(cursor, both, "1997-02-01", "00", mod="Y")
    add_month(cursor, both, "1998-01-01", "RA")

    for loan in (paid, gap):
        add_month(cursor, loan, basetime, "01", deferral="C")
        terminate(cursor, loan, "1997-03-01", "01")
    add_month(cursor, paid, "1997-02-01", "02")

    for loan in (late, unknown):
        add_month(cursor, loan, basetime, "03", mod="Y")
        for month in range(2, 13):
            code = "XX" if loan == unknown and month == 6 else "00"
            add_month(cursor, loan, f"1997-{month:02d}-01", code)
        add_month(cursor, loan, "1998-01-01", "00")
        add_month(cursor, loan, "1998-02-01", "03")

    add_month(cursor, loss, basetime, "00", mod="Y")
    terminate(cursor, loss, "1997-05-01", "03")
    add_month(cursor, historical, basetime, "00", mod="P", deferral="P")

    assert {
        loan: (treatment, outcome) for loan, treatment, outcome in cursor.execute(
            """SELECT loan_id, treatment, redefaulted FROM V_WORKOUT_OUTCOME
               WHERE loan_id IN (:1, :2, :3, :4, :5, :6, :7)""",
            [both, paid, gap, late, loss, historical, unknown],
        )
    } == {
        both: ("BOTH", 1), paid: ("DEFERRAL", 0), gap: ("DEFERRAL", None),
        late: ("MODIFICATION", 0), loss: ("MODIFICATION", 1), unknown: ("MODIFICATION", None),
    }


def test_report_queries_return_summary_columns(cursor):
    for query in REPORT_QUERIES.values():
        cursor.execute(query)
        columns = {column.name for column in cursor.description}
        assert {"LOAN_ID", "LOAN_SEQ_NO"}.isdisjoint(columns)
    cursor.execute(REPORT_QUERIES["coverage"])
    assert [column.name for column in cursor.description] == [
        "FIRST_PERIOD", "LAST_PERIOD", "PERIODS", "LOAN_MONTH_ROWS", "SCHEMA_SEGMENT_BYTES",
    ]
    assert len(cursor.fetchall()) == 1

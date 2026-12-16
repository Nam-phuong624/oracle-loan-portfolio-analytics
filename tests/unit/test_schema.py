from datetime import date
from uuid import uuid4

import oracledb
import pytest

from credit_sql.db import connect


@pytest.fixture
def cursor():
    with connect() as connection, connection.cursor() as cur:
        try:
            yield cur
        finally:
            connection.rollback()


@pytest.fixture
def loan(cursor):
    loan_id = cursor.var(int)
    loan_seq_no = f"TEST{uuid4().hex[:8]}"
    cursor.execute(
        """INSERT INTO loan (loan_seq_no, vintage_year, orig_upb, occupancy_status)
           VALUES (:seq, 1999, 100000, 'P') RETURNING loan_id INTO :id""",
        seq=loan_seq_no,
        id=loan_id,
    )
    return loan_id.getvalue()[0], loan_seq_no


def test_origination_checks_identity_alternate_key_and_amount(cursor, loan):
    loan_id, seq = loan
    assert loan_id > 0
    insert = """INSERT INTO loan (loan_seq_no, vintage_year, orig_upb, occupancy_status)
                VALUES (:seq, 1999, :upb, :occupancy)"""

    with pytest.raises(oracledb.IntegrityError, match="ORA-00001"):
        cursor.execute(insert, seq=seq, upb=100000, occupancy="P")

    with pytest.raises(oracledb.IntegrityError, match="ORA-02290"):
        cursor.execute(insert, seq=f"TEST{uuid4().hex[:8]}", upb=0, occupancy="P")

    with pytest.raises(oracledb.IntegrityError, match="ORA-02291"):
        cursor.execute(insert, seq=f"TEST{uuid4().hex[:8]}", upb=100000, occupancy="?")


def test_monthly_history_preserves_codes_and_calculates_delinquency(cursor, loan):
    # Dùng partition gốc để rollback không sinh thêm partition theo tháng.
    insert = """INSERT INTO loan_month
                   (loan_id, period, current_upb, delinq_code, bankruptcy_cramdown_costs)
                VALUES (:id, :period, 100000, :code, 12.75)"""
    loan_id = loan[0]
    codes = [("00", 0), ("01", 1), ("99", 99), ("RA", None), ("XX", None)]
    for month, (code, _) in enumerate(codes, start=1):
        cursor.execute(insert, id=loan_id, period=date(1998, month, 1), code=code)

    cursor.execute(
        """SELECT delinq_code, delinq_months, bankruptcy_cramdown_costs FROM loan_month
           WHERE loan_id = :id ORDER BY period""",
        id=loan_id,
    )
    assert cursor.fetchall() == [(code, months, 12.75) for code, months in codes]

    with pytest.raises(oracledb.IntegrityError, match="ORA-00001"):
        cursor.execute(insert, id=loan_id, period=date(1998, 1, 1), code="02")

    with pytest.raises(oracledb.IntegrityError, match="ORA-02290"):
        cursor.execute(insert, id=loan_id, period=date(1998, 6, 2), code="00")

    with pytest.raises(oracledb.IntegrityError, match="ORA-02291"):
        cursor.execute(insert, id=loan_id, period=date(1998, 6, 1), code="ZZ")


def test_loss_requires_eligible_termination_and_preserves_signed_amount(cursor, loan):
    loan_id = loan[0]
    insert_loss = "INSERT INTO loan_loss (loan_id, actual_loss) VALUES (:id, -12.75)"
    insert_termination = """INSERT INTO loan_termination
        (loan_id, zero_balance_code, zero_balance_date)
        VALUES (:id, :code, :period)"""

    with pytest.raises(oracledb.IntegrityError, match="ORA-02291"):
        cursor.execute(insert_loss, id=loan_id)

    with pytest.raises(oracledb.IntegrityError, match="ORA-02290"):
        cursor.execute(insert_termination, id=loan_id, code="01", period=date(2005, 1, 2))

    cursor.execute(insert_termination, id=loan_id, code="01", period=date(2005, 1, 1))
    with pytest.raises(oracledb.IntegrityError, match="ORA-02291"):
        cursor.execute(insert_loss, id=loan_id)

    cursor.execute("UPDATE loan_termination SET zero_balance_code = '09' WHERE loan_id = :id", id=loan_id)
    cursor.execute(insert_loss, id=loan_id)

    with pytest.raises(oracledb.IntegrityError, match="ORA-02292"):
        cursor.execute("UPDATE loan_termination SET zero_balance_code = '16' WHERE loan_id = :id", id=loan_id)

    with pytest.raises(oracledb.IntegrityError, match="ORA-02292"):
        cursor.execute("DELETE FROM loan_termination WHERE loan_id = :id", id=loan_id)

    cursor.execute(
        """SELECT t.zero_balance_code, l.actual_loss FROM loan_termination t
           JOIN loan_loss l ON l.loan_id = t.loan_id WHERE t.loan_id = :id""",
        id=loan_id,
    )
    assert cursor.fetchone() == ("09", -12.75)


def test_monthly_partitioning_and_local_pk(cursor):
    cursor.execute(
        """SELECT t.partitioning_type, t.interval, i.locality
           FROM user_part_tables t
           JOIN user_constraints c ON c.table_name = t.table_name AND c.constraint_type = 'P'
           JOIN user_part_indexes i ON i.index_name = c.index_name
           WHERE t.table_name = 'LOAN_MONTH'"""
    )
    assert cursor.fetchone() == ("RANGE", "NUMTOYMINTERVAL(1, 'MONTH')", "LOCAL")

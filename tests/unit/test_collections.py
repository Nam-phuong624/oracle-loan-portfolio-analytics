from datetime import datetime
from uuid import uuid4

import numpy as np
import oracledb
import pytest
from sklearn.linear_model import LogisticRegression
from sklearn.preprocessing import StandardScaler

from credit_sql.collections import fit_coefficients
from credit_sql.db import connect


@pytest.fixture
def cursor():
    with connect() as connection, connection.cursor() as cursor:
        cursor.execute(
            """INSERT ALL
                   INTO collection_model VALUES (DATE '1997-01-01', -3, 1, 0.5, 0.1, 0, 0, 0, 0, 0)
                   INTO collection_model VALUES (DATE '1997-09-01', 10, 0, 0, 0, 0, 0, 0, 0, 0)
               SELECT 1 FROM dual"""
        )
        try:
            yield cursor
        finally:
            connection.rollback()


def add_loan(cursor):
    loan_id = cursor.var(oracledb.DB_TYPE_NUMBER)
    cursor.execute(
        """INSERT INTO loan (loan_seq_no, vintage_year, orig_upb)
           VALUES (:seq_no, 9975, 10000) RETURNING loan_id INTO :loan_id""",
        seq_no="CL" + uuid4().hex[:10], loan_id=loan_id,
    )
    return loan_id.getvalue()[0]


def add_month(cursor, loan_id, period, code, *, upb=1000, eltv=None):
    cursor.execute(
        """INSERT INTO loan_month (loan_id, period, current_upb, delinq_code, eltv)
           VALUES (:id, :period, :upb, :code, :eltv)""",
        id=loan_id, period=datetime.fromisoformat(period), upb=upb, code=code, eltv=eltv,
    )


def terminate(cursor, loan_id, period, code):
    cursor.execute(
        """INSERT INTO loan_termination (loan_id, zero_balance_date, zero_balance_code)
           VALUES (:id, :period, :code)""",
        id=loan_id, period=datetime.fromisoformat(period), code=code,
    )


def test_fitted_coefficients_are_on_original_scale():
    features = np.array([[0, 20, 1], [0, 40, 1], [1, 30, 1], [3, 70, 1], [4, 80, 1]])
    outcomes = np.array([0, 0, 1, 0, 1])
    intercept, weights = fit_coefficients(features, outcomes)
    scaled = StandardScaler().fit_transform(features)
    reference = LogisticRegression(max_iter=500).fit(scaled, outcomes)
    np.testing.assert_allclose(intercept + features @ weights, reference.decision_function(scaled))


def test_fit_requires_both_outcomes():
    with pytest.raises(ValueError, match="cả khoản"):
        fit_coefficients(np.array([[1], [2]]), np.array([0, 0]))


def test_oracle_scores_features_and_exact_outcome_window(cursor):
    period = "1998-01-01"
    event, outside, loss, paid, unknown, closed, reo, already_d90 = [add_loan(cursor) for _ in range(8)]
    for loan, code in [
        (event, "00"), (outside, "00"), (loss, "00"), (paid, "00"), (unknown, "XX"),
        (closed, "03"), (reo, "00"), (already_d90, "03"),
    ]:
        add_month(cursor, loan, period, code)
    add_month(cursor, event, "1997-11-01", "03")
    add_month(cursor, event, "1997-12-01", "02")
    add_month(cursor, event, "1998-07-01", "03")
    add_month(cursor, outside, "1998-08-01", "03")
    terminate(cursor, loss, "1998-07-01", "09")
    terminate(cursor, paid, "1998-03-01", "01")
    add_month(cursor, paid, "1998-03-01", "RA")
    terminate(cursor, closed, period, "02")
    add_month(cursor, reo, "1998-02-01", "RA")

    p = datetime.fromisoformat(period)
    cursor.callproc("pkg_collections.refresh_period", [p])
    results = {
        loan: (pd, outcome, model)
        for loan, pd, outcome, model in cursor.execute(
            """SELECT loan_id, pd_6m, outcome_d90_6m, training_period
               FROM collection_score WHERE period = :p""", p=p,
        )
    }
    assert {loan: row[1] for loan, row in results.items()} == {
        event: 1, outside: 0, loss: 1, paid: 0, reo: 1, already_d90: 0,
    }
    assert {row[2] for row in results.values()} == {datetime(1997, 1, 1)}
    assert results[event][0] == pytest.approx(1 / (1 + np.exp(1.7)))
    assert results[outside][0] == pytest.approx(1 / (1 + np.exp(3)))


def test_queue_caps_ranks_reruns_and_status_audit(cursor):
    period = "1998-02-01"
    p = datetime.fromisoformat(period)
    first, overflow, workout, contact, monitor = [add_loan(cursor) for _ in range(5)]
    for loan, code, upb, eltv in [
        (first, "03", 1000, 120), (overflow, "03", 900, None), (workout, "03", 700, 85),
        (contact, "01", 600, 85), (monitor, "00", 600, 85),
    ]:
        add_month(cursor, loan, period, code, upb=upb, eltv=eltv)
    cursor.execute("UPDATE collection_capacity SET capacity = 1 WHERE strategy_code = 'SPECIALIST'")

    sql = """SELECT loan_id, priority_rank, strategy_code, expected_loss, status
             FROM collection_queue WHERE period = :p ORDER BY priority_rank"""
    cursor.callproc("pkg_collections.refresh_period", [p])
    queue = cursor.execute(sql, p=p).fetchall()
    assert [(loan, rank, code) for loan, rank, code, _, _ in queue] == [
        (first, 1, "SPECIALIST"), (workout, 2, "WORKOUT"), (contact, 3, "CONTACT"), (monitor, 4, "MONITOR"),
    ]
    assert [row[3] for row in queue] == sorted((row[3] for row in queue), reverse=True)
    first_pd = cursor.execute(
        "SELECT pd_6m FROM collection_score WHERE period = :p AND loan_id = :loan", p=p, loan=first,
    ).fetchone()[0]
    assert queue[0][3] == pytest.approx(round(1000 * 0.35 * first_pd, 2))
    cursor.callproc("pkg_collections.refresh_period", [p])
    assert cursor.execute(sql, p=p).fetchall() == queue

    for status in ("PENDING", "IN_PROGRESS", "DONE"):
        cursor.execute(
            "UPDATE collection_queue SET status = :status WHERE period = :p AND loan_id = :loan",
            status=status, p=p, loan=first,
        )
    assert cursor.execute(
        """SELECT old_status, new_status, changed_by FROM collection_queue_audit
           WHERE period = :p AND loan_id = :loan ORDER BY audit_id""", p=p, loan=first,
    ).fetchall() == [("PENDING", "IN_PROGRESS", "CREDIT_APP"), ("IN_PROGRESS", "DONE", "CREDIT_APP")]
    cursor.execute(
        "UPDATE loan_month SET current_upb = 9000 WHERE period = :p AND loan_id = :loan",
        p=p, loan=overflow,
    )
    cursor.callproc("pkg_collections.refresh_period", [p])
    result = cursor.execute(sql, p=p).fetchall()
    assert result == [(*queue[0][:-1], "DONE"), *queue[1:]]


def test_refresh_rejects_invalid_period():
    with connect() as connection, connection.cursor() as cursor:
        for period in (None, datetime(1998, 1, 2)):
            with pytest.raises(oracledb.DatabaseError, match="ORA-20071"):
                cursor.callproc("pkg_collections.refresh_period", [period])

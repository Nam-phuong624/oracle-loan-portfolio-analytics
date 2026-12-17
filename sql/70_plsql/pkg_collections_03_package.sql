CREATE OR REPLACE PACKAGE pkg_collections AS
    PROCEDURE refresh_period(p_period IN DATE);
    PROCEDURE run_monthly;
END pkg_collections;
/

CREATE OR REPLACE PACKAGE BODY pkg_collections AS
    c_lgd CONSTANT NUMBER := 0.35;

    PROCEDURE log_error(p_period DATE, p_code NUMBER, p_message VARCHAR2) IS
        PRAGMA AUTONOMOUS_TRANSACTION;
    BEGIN
        INSERT INTO collection_run_error (period, error_code, error_message)
        VALUES (p_period, p_code, SUBSTR(p_message, 1, 1000));
        COMMIT;
    EXCEPTION
        WHEN OTHERS THEN
            ROLLBACK;
    END log_error;

    PROCEDURE score_period(p_period DATE) IS
        l_model collection_model%ROWTYPE;
        l_has_horizon NUMBER;
        TYPE loan_list IS TABLE OF collection_score.loan_id%TYPE INDEX BY PLS_INTEGER;
        TYPE pd_list IS TABLE OF collection_score.pd_6m%TYPE INDEX BY PLS_INTEGER;
        TYPE outcome_list IS TABLE OF collection_score.outcome_d90_6m%TYPE INDEX BY PLS_INTEGER;
        l_loans loan_list;
        l_pds pd_list;
        l_outcomes outcome_list;
        CURSOR c_scores IS
            SELECT loan_id, 1 / (1 + EXP(-LEAST(30, GREATEST(-30, log_odds)))),
                   CASE WHEN l_has_horizon = 1 THEN outcome_d90_6m END
            FROM (
                SELECT loan_id, outcome_d90_6m,
                       l_model.intercept + l_model.delinquency * delinquency
                       + l_model.prior_delinquency * prior_delinquency
                       + l_model.recent_peak * recent_peak + l_model.credit_risk * credit_risk
                       + l_model.leverage * leverage + l_model.age_years * age_years
                       + l_model.modified * modified + l_model.missing_prior * missing_prior
                           AS log_odds
                FROM v_collection_observation
                WHERE period = p_period
            );
    BEGIN
        SELECT * INTO l_model
        FROM collection_model
        WHERE training_period <= ADD_MONTHS(p_period, -6)
        ORDER BY training_period DESC FETCH FIRST 1 ROW ONLY;

        SELECT COUNT(*) INTO l_has_horizon
        FROM loan_month
        WHERE period >= ADD_MONTHS(p_period, 6) AND ROWNUM = 1;

        DELETE FROM collection_score WHERE period = p_period;
        OPEN c_scores;
        LOOP
            FETCH c_scores BULK COLLECT INTO l_loans, l_pds, l_outcomes LIMIT 5000;
            EXIT WHEN l_loans.COUNT = 0;
            FORALL i IN 1 .. l_loans.COUNT
                INSERT INTO collection_score (period, loan_id, pd_6m, outcome_d90_6m, training_period)
                VALUES (p_period, l_loans(i), l_pds(i), l_outcomes(i), l_model.training_period);
        END LOOP;
        CLOSE c_scores;
    EXCEPTION
        WHEN NO_DATA_FOUND THEN
            RAISE_APPLICATION_ERROR(-20072, 'Chua co mo hinh du cua so sau thang tai ky cham diem.');
    END score_period;

    PROCEDURE build_queue(p_period DATE) IS
        l_started NUMBER;
    BEGIN
        LOCK TABLE collection_queue IN SHARE ROW EXCLUSIVE MODE;
        SELECT COUNT(*) INTO l_started FROM dual
        WHERE EXISTS (SELECT 1 FROM collection_queue_audit WHERE period = p_period)
           OR EXISTS (SELECT 1 FROM collection_queue WHERE period = p_period AND status <> 'PENDING');
        IF l_started > 0 THEN
            RETURN;
        END IF;

        DELETE FROM collection_queue WHERE period = p_period;
        INSERT INTO collection_queue (period, loan_id, priority_rank, strategy_code, expected_loss)
        WITH candidates AS (
            SELECT s.loan_id, s.pd_6m, ROUND(s.pd_6m * m.current_upb * c_lgd, 2) AS expected_loss,
                   CASE
                       WHEN (m.delinq_months >= 3 OR m.delinq_code = 'RA')
                            AND (m.eltv >= 100 OR m.eltv IS NULL) THEN 'SPECIALIST'
                       WHEN m.delinq_months >= 2 OR m.delinq_code = 'RA' OR s.pd_6m >= 0.30 THEN 'WORKOUT'
                       WHEN m.delinq_months = 1 OR s.pd_6m >= 0.10 THEN 'CONTACT'
                       ELSE 'MONITOR'
                   END AS strategy_code
            FROM collection_score s
            JOIN loan_month m ON m.loan_id = s.loan_id AND m.period = s.period
            WHERE s.period = p_period
        ), ranked AS (
            SELECT c.*, k.capacity,
                   ROW_NUMBER() OVER (
                       PARTITION BY c.strategy_code ORDER BY c.expected_loss DESC, c.pd_6m DESC, c.loan_id
                   ) AS strategy_rank
            FROM candidates c
            JOIN collection_capacity k ON k.strategy_code = c.strategy_code
        )
        SELECT p_period, loan_id,
               ROW_NUMBER() OVER (ORDER BY expected_loss DESC, pd_6m DESC, loan_id),
               strategy_code, expected_loss
        FROM ranked
        WHERE strategy_rank <= capacity;
    END build_queue;

    PROCEDURE refresh_period(p_period IN DATE) IS
    BEGIN
        IF p_period IS NULL OR p_period <> TRUNC(p_period, 'MM') THEN
            RAISE_APPLICATION_ERROR(-20071, 'Ky cham diem phai la ngay dau thang.');
        END IF;
        SAVEPOINT collection_refresh;
        BEGIN
            LOCK TABLE collection_score IN SHARE ROW EXCLUSIVE MODE;
            score_period(p_period);
            build_queue(p_period);
        EXCEPTION
            WHEN OTHERS THEN
                ROLLBACK TO collection_refresh;
                log_error(p_period, SQLCODE, SQLERRM);
                RAISE;
        END;
    END refresh_period;

    PROCEDURE run_monthly IS
        l_period DATE := ADD_MONTHS(TRUNC(SYSDATE, 'MM'), -1);
        l_has_data NUMBER;
    BEGIN
        SELECT COUNT(*) INTO l_has_data FROM loan_month WHERE period = l_period AND ROWNUM = 1;
        IF l_has_data = 1 THEN
            refresh_period(l_period);
            COMMIT;
        END IF;
    END run_monthly;
END pkg_collections;
/

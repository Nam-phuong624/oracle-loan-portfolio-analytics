CREATE OR REPLACE PACKAGE pkg_provision AS
    PROCEDURE refresh_period(p_period IN DATE);
END pkg_provision;
/

CREATE OR REPLACE PACKAGE BODY pkg_provision AS
    TYPE state_pd IS RECORD (
        cur NUMBER,
        d30 NUMBER,
        d60 NUMBER
    );

    TYPE transition_row IS RECORD (
        to_cur NUMBER,
        to_d30 NUMBER,
        to_d60 NUMBER,
        to_default NUMBER
    );
    TYPE transition_matrix IS TABLE OF transition_row INDEX BY VARCHAR2(13);

    FUNCTION load_transitions RETURN transition_matrix IS
        transitions transition_matrix;
        row_key VARCHAR2(13);
    BEGIN
        FOR r IN (
            SELECT s.scenario_code, m.from_bucket,
                   SUM(CASE WHEN m.to_bucket = 'CUR' THEN m.loan_count ELSE 0 END) / SUM(m.loan_count) AS to_cur,
                   SUM(CASE WHEN m.to_bucket = 'D30' THEN m.loan_count ELSE 0 END) / SUM(m.loan_count) AS to_d30,
                   SUM(CASE WHEN m.to_bucket = 'D60' THEN m.loan_count ELSE 0 END) / SUM(m.loan_count) AS to_d60,
                   SUM(CASE WHEN m.to_bucket IN ('D90', 'D120P', 'LOSS') THEN m.loan_count ELSE 0 END)
                       / SUM(m.loan_count) AS to_default
            FROM stress_scenario s
            JOIN mart_roll_rate m ON m.period BETWEEN s.roll_from AND s.roll_through
            WHERE m.from_bucket IN ('CUR', 'D30', 'D60')
            GROUP BY s.scenario_code, m.from_bucket
            HAVING SUM(m.loan_count) > 0
        ) LOOP
            row_key := r.scenario_code || '/' || r.from_bucket;
            transitions(row_key).to_cur := r.to_cur;
            transitions(row_key).to_d30 := r.to_d30;
            transitions(row_key).to_d60 := r.to_d60;
            transitions(row_key).to_default := r.to_default;
        END LOOP;
        RETURN transitions;
    END load_transitions;

    FUNCTION estimate_pd(p_scenario IN VARCHAR2, transitions IN transition_matrix) RETURN state_pd IS
        pd state_pd;
        next_pd state_pd;

        FUNCTION next_step(p_from IN VARCHAR2, p_pd IN state_pd) RETURN NUMBER IS
            r transition_row := transitions(p_scenario || '/' || p_from);
        BEGIN
            -- Vỡ nợ có xác suất 1, nhóm rời danh mục có xác suất 0 ở mọi bước.
            RETURN r.to_default + r.to_cur * p_pd.cur + r.to_d30 * p_pd.d30 + r.to_d60 * p_pd.d60;
        END next_step;
    BEGIN
        IF NOT transitions.EXISTS(p_scenario || '/CUR') OR NOT transitions.EXISTS(p_scenario || '/D30')
           OR NOT transitions.EXISTS(p_scenario || '/D60') THEN
            RAISE_APPLICATION_ERROR(-20082, 'Thieu quan sat roll rate cho kich ban ' || p_scenario);
        END IF;

        pd.cur := 0;
        pd.d30 := 0;
        pd.d60 := 0;
        FOR month_no IN 1..12 LOOP
            next_pd.cur := next_step('CUR', pd);
            next_pd.d30 := next_step('D30', pd);
            next_pd.d60 := next_step('D60', pd);
            pd := next_pd;
        END LOOP;
        RETURN pd;
    END estimate_pd;

    PROCEDURE refresh_period(p_period IN DATE) IS
        transitions transition_matrix;
        base_pd state_pd;
        adverse_pd state_pd;
        severe_pd state_pd;
    BEGIN
        SAVEPOINT ecl_refresh_period;
        IF p_period IS NULL OR p_period <> TRUNC(p_period, 'MM') THEN
            RAISE_APPLICATION_ERROR(-20081, 'Ky bao cao phai la ngay dau thang luc 00:00');
        END IF;

        LOCK TABLE ecl_loan IN SHARE ROW EXCLUSIVE MODE;
        transitions := load_transitions;
        base_pd := estimate_pd('BASE', transitions);
        adverse_pd := estimate_pd('ADVERSE', transitions);
        severe_pd := estimate_pd('SEVERE', transitions);

        DELETE FROM ecl_loan WHERE period = p_period;

        INSERT INTO ecl_loan (period, scenario_code, loan_id, stage, pd_12m, lgd, ead, ecl)
        WITH scenario_pd AS (
            SELECT 'BASE' AS scenario_code, base_pd.cur AS cur, base_pd.d30 AS d30, base_pd.d60 AS d60 FROM dual
            UNION ALL SELECT 'ADVERSE', adverse_pd.cur, adverse_pd.d30, adverse_pd.d60 FROM dual
            UNION ALL SELECT 'SEVERE', severe_pd.cur, severe_pd.d30, severe_pd.d60 FROM dual
        ), loss_severity AS (
            SELECT l.vintage_year,
                   ROUND(LEAST(2, GREATEST(0, SUM(x.actual_loss) / SUM(t.removal_upb))), 14) AS lgd
            FROM loan_loss x
            JOIN loan_termination t ON t.loss_eligible_loan_id = x.loan_id
            JOIN loan l ON l.loan_id = x.loan_id
            WHERE x.actual_loss IS NOT NULL AND t.removal_upb > 0
              AND t.zero_balance_date <= p_period
            GROUP BY GROUPING SETS ((l.vintage_year), ())
        ), exposure AS (
            SELECT m.loan_id, m.delinq_months, m.current_upb AS ead,
                   CASE WHEN m.delinq_code = 'RA' OR m.delinq_months >= 3 THEN 3
                        WHEN m.delinq_months IN (1, 2) THEN 2 ELSE 1 END AS stage,
                   COALESCE(v.lgd, (SELECT lgd FROM loss_severity WHERE vintage_year IS NULL)) AS lgd
            FROM loan_month m
            JOIN loan l ON l.loan_id = m.loan_id
            LEFT JOIN loss_severity v ON v.vintage_year = l.vintage_year
            WHERE m.period = p_period AND m.current_upb > 0
              AND NOT EXISTS (
                  SELECT 1 FROM loan_termination t
                  WHERE t.loan_id = m.loan_id AND t.zero_balance_date <= p_period
              )
        ), scored AS (
            SELECT s.scenario_code, e.loan_id, e.stage, e.lgd, e.ead,
                   ROUND(CASE WHEN e.stage = 3 THEN 1 WHEN e.delinq_months = 1 THEN s.d30
                              WHEN e.delinq_months = 2 THEN s.d60 ELSE s.cur END, 14) AS pd_12m
            FROM exposure e
            CROSS JOIN scenario_pd s
        )
        SELECT p_period, scenario_code, loan_id, stage, pd_12m, lgd, ead, ROUND(pd_12m * lgd * ead, 2)
        FROM scored;
    EXCEPTION
        WHEN OTHERS THEN
            ROLLBACK TO ecl_refresh_period;
            RAISE;
    END refresh_period;
END pkg_provision;
/

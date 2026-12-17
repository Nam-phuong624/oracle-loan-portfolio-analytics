CREATE OR REPLACE PACKAGE PKG_MARTS AS
    -- Caller chốt giao dịch sau khi kiểm tra kết quả.
    PROCEDURE REFRESH_ALL;
    PROCEDURE REFRESH_MONTH(p_period IN DATE);
END PKG_MARTS;
/

CREATE OR REPLACE PACKAGE BODY PKG_MARTS AS
    PROCEDURE lock_refresh IS
    BEGIN
        LOCK TABLE MART_PORTFOLIO_MONTH IN EXCLUSIVE MODE NOWAIT;
        LOCK TABLE LOAN, LOAN_MONTH, LOAN_TERMINATION, LOAN_LOSS IN SHARE MODE NOWAIT;
    END lock_refresh;

    PROCEDURE load_month(p_period IN DATE) IS
        v_next_period CONSTANT DATE := ADD_MONTHS(p_period, 1);
    BEGIN
        INSERT INTO MART_PORTFOLIO_MONTH (period, bucket, loan_count, upb)
        SELECT period, bucket, COUNT(*), SUM(current_upb)
        FROM V_LOAN_MONTH_BUCKET
        WHERE period = p_period
        GROUP BY period, bucket;

        INSERT INTO MART_ROLL_RATE (period, from_bucket, to_bucket, loan_count, rate)
        SELECT p_period, from_bucket, to_bucket, loan_count,
               RATIO_TO_REPORT(loan_count) OVER (PARTITION BY from_bucket)
        FROM (
            SELECT /*+ USE_HASH(n) */ a.bucket AS from_bucket,
                   COALESCE(n.bucket, 'OTHER') AS to_bucket, COUNT(*) AS loan_count
            FROM V_LOAN_MONTH_BUCKET a
            LEFT JOIN (
                SELECT loan_id, bucket
                FROM V_LOAN_MONTH_BUCKET
                WHERE period = v_next_period
            ) n ON n.loan_id = a.loan_id
            WHERE a.period = p_period AND a.bucket IN ('CUR', 'D30', 'D60', 'D90', 'D120P')
            GROUP BY a.bucket, COALESCE(n.bucket, 'OTHER')
        );
    END load_month;

    PROCEDURE REFRESH_MONTH(p_period IN DATE) IS
    BEGIN
        SAVEPOINT refresh_marts;
        IF p_period IS NULL OR p_period <> TRUNC(p_period, 'MM') THEN
            RAISE_APPLICATION_ERROR(-20061, 'Kỳ báo cáo phải là ngày đầu tháng.');
        END IF;
        lock_refresh;
        DELETE FROM MART_PORTFOLIO_MONTH WHERE period = p_period;
        DELETE FROM MART_ROLL_RATE WHERE period = p_period;
        load_month(p_period);
    EXCEPTION WHEN OTHERS THEN
        ROLLBACK TO refresh_marts;
        RAISE;
    END REFRESH_MONTH;

    PROCEDURE REFRESH_ALL IS
        v_period DATE;
        v_last_period DATE;
    BEGIN
        SAVEPOINT refresh_marts;
        lock_refresh;

        DELETE FROM MART_PORTFOLIO_MONTH;
        DELETE FROM MART_ROLL_RATE;
        DELETE FROM MART_VINTAGE;
        DELETE FROM MART_LOSS_SEVERITY;
        DELETE FROM MART_WORKOUT;

        SELECT MIN(period), MAX(period) INTO v_period, v_last_period FROM loan_month;
        WHILE v_period <= v_last_period LOOP
            load_month(v_period);
            v_period := ADD_MONTHS(v_period, 1);
        END LOOP;

        INSERT INTO MART_VINTAGE (vintage_year, loan_age, loans, cum_ever_d90, cum_rate)
        WITH vintage_events AS (
            SELECT vintage_year, first_d90_age, COUNT(*) AS loans, MAX(last_age) AS last_age
            FROM V_VINTAGE_LOAN
            GROUP BY vintage_year, first_d90_age
        ), cohorts AS (
            SELECT vintage_year, SUM(loans) AS loans, MAX(last_age) AS last_age
            FROM vintage_events
            GROUP BY vintage_year
        ), ages AS (
            SELECT LEVEL - 1 AS loan_age FROM dual
            CONNECT BY LEVEL <= (SELECT MAX(last_age) + 1 FROM cohorts)
        ), curves AS (
            SELECT c.vintage_year, a.loan_age, c.loans,
                   SUM(COALESCE(e.loans, 0)) OVER (
                       PARTITION BY c.vintage_year ORDER BY a.loan_age ROWS UNBOUNDED PRECEDING
                   ) AS cum_ever_d90
            FROM cohorts c
            JOIN ages a ON a.loan_age <= c.last_age
            LEFT JOIN vintage_events e ON e.vintage_year = c.vintage_year AND e.first_d90_age = a.loan_age
        )
        SELECT vintage_year, loan_age, loans, cum_ever_d90, cum_ever_d90 / loans FROM curves;

        INSERT INTO MART_LOSS_SEVERITY (segment_type, segment_value, loans, net_loss, removal_upb, severity)
        SELECT segment_type, segment_value, loans, net_loss, removal_upb, severity
        FROM V_MART_LOSS_SEVERITY;

        INSERT INTO MART_WORKOUT (treatment, loans, treated_loans, redefaulted_loans, redefault_12m)
        SELECT treatment, COUNT(redefaulted), COUNT(*), COUNT(CASE WHEN redefaulted = 1 THEN 1 END),
               AVG(redefaulted)
        FROM V_WORKOUT_OUTCOME
        GROUP BY treatment;
    EXCEPTION WHEN OTHERS THEN
        ROLLBACK TO refresh_marts;
        RAISE;
    END REFRESH_ALL;
END PKG_MARTS;
/

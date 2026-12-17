CREATE OR REPLACE PACKAGE PKG_DQ AUTHID DEFINER AS
    -- Bên gọi COMMIT để lưu cả lần chạy, hoặc ROLLBACK.
    PROCEDURE run_all(p_run_id OUT NUMBER);
    PROCEDURE run_all;

    -- Kiểm tra một khoản vay, không ghi DQ_RESULT.
    FUNCTION check_loan(p_rule_id VARCHAR2, p_loan_id NUMBER) RETURN NUMBER;
END PKG_DQ;
/

CREATE OR REPLACE PACKAGE BODY PKG_DQ AS
    FUNCTION count_failures(
        p_rule_id DQ_RULE.RULE_ID%TYPE,
        p_check_sql DQ_RULE.CHECK_SQL%TYPE,
        p_loan_id NUMBER
    ) RETURN NUMBER IS
        v_failed NUMBER;
    BEGIN
        EXECUTE IMMEDIATE p_check_sql INTO v_failed USING p_loan_id;
        IF v_failed IS NULL OR v_failed < 0 OR v_failed <> TRUNC(v_failed) THEN
            RAISE_APPLICATION_ERROR(-20040, 'Câu kiểm tra phải trả về số đếm nguyên không âm.');
        END IF;
        RETURN v_failed;
    EXCEPTION
        WHEN OTHERS THEN
            RAISE_APPLICATION_ERROR(
                -20041, 'Quy tắc ' || p_rule_id || ': ' || SUBSTR(SQLERRM, 1, 500), TRUE
            );
    END count_failures;

    FUNCTION check_loan(p_rule_id VARCHAR2, p_loan_id NUMBER) RETURN NUMBER IS
        v_check_sql DQ_RULE.CHECK_SQL%TYPE;
    BEGIN
        IF p_loan_id IS NULL THEN
            RAISE_APPLICATION_ERROR(-20042, 'Cần mã khoản vay khi kiểm tra riêng.');
        END IF;
        SELECT check_sql INTO v_check_sql FROM dq_rule WHERE rule_id = p_rule_id;
        RETURN count_failures(p_rule_id, v_check_sql, p_loan_id);
    END check_loan;

    PROCEDURE run_all(p_run_id OUT NUMBER) IS
        v_run_id NUMBER;
        v_failed NUMBER;
        v_all_loans NUMBER := NULL;
    BEGIN
        SAVEPOINT dq_run_start;
        FOR rule IN (SELECT rule_id, rule_name, severity, check_sql FROM dq_rule ORDER BY rule_id) LOOP
            IF v_run_id IS NULL THEN
                v_run_id := dq_run_seq.NEXTVAL;
            END IF;
            v_failed := count_failures(rule.rule_id, rule.check_sql, v_all_loans);
            INSERT INTO dq_result (run_id, rule_id, rule_name, severity, failed_rows, checked_at)
            VALUES (v_run_id, rule.rule_id, rule.rule_name, rule.severity, v_failed, SYSTIMESTAMP);
        END LOOP;
        IF v_run_id IS NULL THEN
            RAISE_APPLICATION_ERROR(-20043, 'Danh mục kiểm tra chưa có quy tắc.');
        END IF;
        p_run_id := v_run_id;
    EXCEPTION
        WHEN OTHERS THEN
            ROLLBACK TO dq_run_start;
            RAISE;
    END run_all;

    PROCEDURE run_all IS
        v_run_id NUMBER;
    BEGIN
        run_all(v_run_id);
    END run_all;
END PKG_DQ;
/

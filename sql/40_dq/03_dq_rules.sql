DECLARE
    PROCEDURE register_rule(
        p_rule_id DQ_RULE.RULE_ID%TYPE,
        p_rule_name DQ_RULE.RULE_NAME%TYPE,
        p_severity DQ_RULE.SEVERITY%TYPE,
        p_check_sql DQ_RULE.CHECK_SQL%TYPE
    ) IS
    BEGIN
        MERGE INTO dq_rule target
        USING (SELECT p_rule_id AS rule_id FROM dual) source
        ON (target.rule_id = source.rule_id)
        WHEN MATCHED THEN UPDATE SET
            target.rule_name = p_rule_name,
            target.severity = p_severity,
            target.check_sql = p_check_sql
        WHEN NOT MATCHED THEN INSERT (rule_id, rule_name, severity, check_sql)
        VALUES (p_rule_id, p_rule_name, p_severity, p_check_sql);
    END register_rule;
BEGIN
    register_rule('MONTH_GAP', 'Thiếu tháng giữa hai kỳ báo cáo', 'WARN', q'~
        WITH history AS (
            SELECT period, LAG(period) OVER (PARTITION BY loan_id ORDER BY period) AS prev_period
            FROM loan_month WHERE loan_id = NVL(:loan_id, loan_id)
        )
        SELECT COUNT(*) FROM history WHERE period > prev_period + INTERVAL '1' MONTH
    ~');

    register_rule('UPB_GROWTH', 'Dư nợ tăng trên 5% và trên 1.000 USD', 'WARN', q'~
        WITH history AS (
            SELECT period, current_upb, mod_flag, payment_deferral_flag,
                   LAG(period) OVER (PARTITION BY loan_id ORDER BY period) AS prev_period,
                   LAG(current_upb) OVER (PARTITION BY loan_id ORDER BY period) AS prev_upb
            FROM loan_month WHERE loan_id = NVL(:loan_id, loan_id)
        )
        SELECT COUNT(*) FROM history
        WHERE period = prev_period + INTERVAL '1' MONTH AND prev_upb > 0
          AND current_upb > GREATEST(prev_upb * 1.05, prev_upb + 1000)
          AND NVL(mod_flag, '-') <> 'Y' AND NVL(payment_deferral_flag, '-') <> 'C'
    ~');

    register_rule('DELINQ_JUMP', 'Quá hạn tăng hơn một tháng giữa hai kỳ liền nhau', 'WARN', q'~
        WITH history AS (
            SELECT period, delinq_months,
                   LAG(period) OVER (PARTITION BY loan_id ORDER BY period) AS prev_period,
                   LAG(delinq_months) OVER (PARTITION BY loan_id ORDER BY period) AS prev_delinquency
            FROM loan_month WHERE loan_id = NVL(:loan_id, loan_id)
        )
        SELECT COUNT(*) FROM history
        WHERE period = prev_period + INTERVAL '1' MONTH
          AND delinq_months > prev_delinquency + 1
    ~');

    register_rule('LOAN_AGE_STEP', 'Tuổi khoản vay lệch số tháng đã trôi qua', 'WARN', q'~
        WITH calendar_months AS (
            SELECT loan_id, loan_age,
                   12 * EXTRACT(YEAR FROM period) + EXTRACT(MONTH FROM period) AS month_no
            FROM loan_month WHERE loan_id = NVL(:loan_id, loan_id)
        ),
        history AS (
            SELECT loan_age, month_no,
                   LAG(loan_age) OVER (PARTITION BY loan_id ORDER BY month_no) AS prev_age,
                   LAG(month_no) OVER (PARTITION BY loan_id ORDER BY month_no) AS prev_month
            FROM calendar_months
        )
        SELECT COUNT(*) FROM history WHERE loan_age - prev_age <> month_no - prev_month
    ~');

    register_rule('LAST_PAID_REGRESSION', 'Kỳ trả gần nhất lùi về quá khứ', 'WARN', q'~
        WITH history AS (
            SELECT last_paid_installment_date,
                   LAG(last_paid_installment_date) OVER (
                       PARTITION BY loan_id ORDER BY period
                   ) AS prev_last_paid
            FROM loan_month WHERE loan_id = NVL(:loan_id, loan_id)
        )
        SELECT COUNT(*) FROM history WHERE last_paid_installment_date < prev_last_paid
    ~');

    register_rule('MONTH_AFTER_TERMINATION', 'Còn dòng tháng sau ngày dư nợ về 0', 'WARN', q'~
        SELECT COUNT(*) FROM loan_month m
        JOIN loan_termination t ON t.loan_id = m.loan_id
        WHERE m.loan_id = NVL(:loan_id, m.loan_id) AND m.period > t.zero_balance_date
    ~');

    register_rule('LOSS_WRONG_CODE', 'Hồ sơ tổn thất thiếu tất toán hoặc sai mã', 'ERROR', q'~
        SELECT COUNT(*) FROM loan_loss l
        LEFT JOIN loan_termination t ON t.loan_id = l.loan_id
        WHERE l.loan_id = NVL(:loan_id, l.loan_id)
          AND (t.loan_id IS NULL OR t.zero_balance_code NOT IN ('02', '03', '09', '15'))
    ~');

    register_rule('LOSS_RECORD_MISSING', 'Thiếu hồ sơ tổn thất theo mã tất toán', 'ERROR', q'~
        SELECT COUNT(*) FROM loan_termination t
        WHERE t.loan_id = NVL(:loan_id, t.loan_id)
          AND t.zero_balance_code IN ('02', '03', '09', '15')
          AND NOT EXISTS (SELECT 1 FROM loan_loss l WHERE l.loan_id = t.loan_id)
    ~');

    register_rule('MATURITY_BEFORE_FIRST_PAY', 'Đáo hạn trước kỳ trả đầu tiên', 'ERROR', q'~
        SELECT COUNT(*) FROM loan
        WHERE loan_id = NVL(:loan_id, loan_id) AND maturity_date < first_payment_date
    ~');

    register_rule('LTV_ABOVE_CLTV', 'LTV giải ngân lớn hơn CLTV', 'WARN', q'~
        SELECT COUNT(*) FROM loan WHERE loan_id = NVL(:loan_id, loan_id) AND orig_ltv > orig_cltv
    ~');

    register_rule('LAST_PAID_AFTER_PERIOD', 'Kỳ trả gần nhất sau kỳ báo cáo', 'WARN', q'~
        SELECT COUNT(*) FROM loan_month
        WHERE loan_id = NVL(:loan_id, loan_id) AND last_paid_installment_date > period
    ~');

    register_rule('UPB_COMPONENT_MISMATCH', 'Tổng hai thành phần lệch dư nợ trên 0,01 USD', 'WARN', q'~
        SELECT COUNT(*) FROM loan_month
        WHERE loan_id = NVL(:loan_id, loan_id)
          AND ABS(current_upb - (interest_bearing_upb + non_interest_bearing_upb)) > 0.01
    ~');

    register_rule('UPB_COMPONENT_NEGATIVE', 'Thành phần dư nợ âm', 'WARN', q'~
        SELECT COUNT(*) FROM loan_month
        WHERE loan_id = NVL(:loan_id, loan_id)
          AND (interest_bearing_upb < 0 OR non_interest_bearing_upb < 0)
    ~');

    register_rule('PAID_WITH_UPB', 'Dư nợ dương tại tháng tất toán mã 01 hoặc 16', 'WARN', q'~
        SELECT COUNT(*) FROM loan_termination t
        JOIN loan_month m ON m.loan_id = t.loan_id AND m.period = t.zero_balance_date
        WHERE t.loan_id = NVL(:loan_id, t.loan_id)
          AND t.zero_balance_code IN ('01', '16') AND m.current_upb > 0
    ~');

    register_rule('TERMINATION_BEFORE_FIRST_PAY', 'Ngày dư nợ về 0 trước kỳ trả đầu tiên', 'WARN', q'~
        SELECT COUNT(*) FROM loan_termination t
        JOIN loan l ON l.loan_id = t.loan_id
        WHERE t.loan_id = NVL(:loan_id, t.loan_id) AND t.zero_balance_date < l.first_payment_date
    ~');
END;
/

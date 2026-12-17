-- Câu hỏi: Bao nhiêu khoản quá hạn trở lại đúng hạn sau một tháng mà không có dấu hiệu hỗ trợ ghi nhận?
WITH history AS (
    SELECT m.loan_id, m.period, m.delinq_months, m.delinq_code,
           CASE WHEN m.mod_flag IS NOT NULL OR m.payment_deferral_flag IS NOT NULL
                     OR m.borrower_assistance_plan IS NOT NULL THEN 1 ELSE 0 END AS assisted
    FROM loan_month m
    LEFT JOIN loan_termination t ON t.loan_id = m.loan_id
    WHERE m.period >= DATE '2008-12-01' AND m.period < DATE '2010-01-01'
      AND m.current_upb > 0
      AND (t.zero_balance_date IS NULL OR t.zero_balance_date > m.period)
), compared AS (
    SELECT h.*,
           LAG(period) OVER (PARTITION BY loan_id ORDER BY period) AS prior_period,
           LAG(delinq_months) OVER (PARTITION BY loan_id ORDER BY period) AS prior_delinquency,
           LAG(delinq_code) OVER (PARTITION BY loan_id ORDER BY period) AS prior_code,
           LAG(assisted) OVER (PARTITION BY loan_id ORDER BY period) AS prior_assisted
    FROM history h
), counts AS (
    SELECT period, COUNT(*) AS observed_delinquent,
           COUNT(CASE WHEN delinq_months = 0 THEN 1 END) AS cures,
           COUNT(CASE WHEN delinq_months = 0 AND assisted = 0 AND prior_assisted = 0
                      THEN 1 END) AS self_cures
    FROM compared
    WHERE period >= DATE '2009-01-01' AND period = ADD_MONTHS(prior_period, 1)
      AND (prior_delinquency > 0 OR prior_code = 'RA')
      AND (delinq_months IS NOT NULL OR delinq_code = 'RA')
    GROUP BY period
)
SELECT period, observed_delinquent, cures, self_cures,
       ROUND(self_cures / observed_delinquent, 8) AS self_cure_rate
FROM counts
ORDER BY period

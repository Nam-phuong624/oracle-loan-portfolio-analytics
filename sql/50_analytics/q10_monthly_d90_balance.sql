-- Câu hỏi: Từng tháng năm 2009 có bao nhiêu dư nợ quá hạn từ 90 ngày trở lên hoặc thuộc diện REO?
WITH calendar (period) AS (
    SELECT DATE '2009-01-01' FROM dual
    UNION ALL
    SELECT ADD_MONTHS(period, 1) FROM calendar WHERE period < DATE '2009-12-01'
), balances AS (
    SELECT m.period, COUNT(*) AS observed_loans, SUM(m.current_upb) AS observed_upb_usd,
           SUM(CASE WHEN m.delinq_months IS NOT NULL OR m.delinq_code = 'RA'
                    THEN m.current_upb ELSE 0 END) AS classified_upb_usd,
           SUM(CASE WHEN m.delinq_months >= 3 OR m.delinq_code = 'RA'
                    THEN m.current_upb ELSE 0 END) AS d90plus_upb_usd
    FROM loan_month m
    LEFT JOIN loan_termination t ON t.loan_id = m.loan_id
    WHERE m.period >= DATE '2009-01-01' AND m.period < DATE '2010-01-01' AND m.current_upb > 0
      AND (t.zero_balance_date IS NULL OR t.zero_balance_date > m.period)
    GROUP BY m.period
)
SELECT c.period, COALESCE(b.observed_loans, 0) AS observed_loans,
       COALESCE(b.observed_upb_usd, 0) AS observed_upb_usd,
       COALESCE(b.classified_upb_usd, 0) AS classified_upb_usd,
       COALESCE(b.d90plus_upb_usd, 0) AS d90plus_upb_usd,
       ROUND(b.d90plus_upb_usd / NULLIF(b.classified_upb_usd, 0), 8) AS d90plus_upb_share
FROM calendar c
LEFT JOIN balances b ON b.period = c.period
ORDER BY c.period

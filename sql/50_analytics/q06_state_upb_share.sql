-- Câu hỏi: Dư nợ đang hoạt động tháng 12/2019 tập trung ở những bang nào?
WITH balances AS (
    SELECT COALESCE(TRIM(l.property_state), 'UNKNOWN') AS property_state,
           COUNT(*) AS active_loans, SUM(m.current_upb) AS current_upb_usd
    FROM loan_month m
    JOIN loan l ON l.loan_id = m.loan_id
    LEFT JOIN loan_termination t ON t.loan_id = m.loan_id
    WHERE m.period = DATE '2019-12-01' AND m.current_upb > 0
      AND (t.zero_balance_date IS NULL OR t.zero_balance_date > m.period)
    GROUP BY COALESCE(TRIM(l.property_state), 'UNKNOWN')
)
SELECT property_state, active_loans, current_upb_usd,
       ROUND(RATIO_TO_REPORT(current_upb_usd) OVER (), 8) AS upb_share
FROM balances
ORDER BY current_upb_usd DESC, property_state

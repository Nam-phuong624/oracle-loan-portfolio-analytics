-- Câu hỏi: Cơ cấu nhóm quá hạn của khoản đang hoạt động thay đổi thế nào tại tháng 12 mỗi năm?
WITH december AS (
    SELECT EXTRACT(YEAR FROM m.period) AS report_year,
           CASE
               WHEN m.delinq_months = 0 THEN 'CUR'
               WHEN m.delinq_months = 1 THEN 'D30'
               WHEN m.delinq_months = 2 THEN 'D60'
               WHEN m.delinq_months = 3 THEN 'D90'
               WHEN m.delinq_months >= 4 OR m.delinq_code = 'RA' THEN 'D120P'
               ELSE 'OTHER'
           END AS bucket
    FROM loan_month m
    LEFT JOIN loan_termination t ON t.loan_id = m.loan_id
    WHERE m.period >= DATE '2008-12-01' AND m.period <= DATE '2019-12-01'
      AND EXTRACT(MONTH FROM m.period) = 12 AND m.current_upb > 0
      AND (t.zero_balance_date IS NULL OR t.zero_balance_date > m.period)
)
SELECT report_year, cur_loans, d30_loans, d60_loans, d90_loans, d120p_loans, other_loans
FROM december
PIVOT (COUNT(*) FOR bucket IN (
    'CUR' AS cur_loans, 'D30' AS d30_loans, 'D60' AS d60_loans,
    'D90' AS d90_loans, 'D120P' AS d120p_loans, 'OTHER' AS other_loans
))
ORDER BY report_year

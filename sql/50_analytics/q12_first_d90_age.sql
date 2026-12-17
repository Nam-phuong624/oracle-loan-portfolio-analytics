-- Câu hỏi: Các khoản chạm D90+ lần đầu được quan sát ở nhóm tuổi nào theo lứa?
WITH adverse AS (
    SELECT m.loan_id, m.loan_age,
           ROW_NUMBER() OVER (PARTITION BY m.loan_id ORDER BY m.period) AS event_number
    FROM loan_month m
    LEFT JOIN loan_termination t ON t.loan_id = m.loan_id
    WHERE m.current_upb > 0 AND (m.delinq_months >= 3 OR m.delinq_code = 'RA')
      AND (t.zero_balance_date IS NULL OR t.zero_balance_date > m.period)
), aged AS (
    SELECT l.vintage_year,
           CASE
               WHEN a.loan_age IS NULL OR a.loan_age < 0 THEN 'UNKNOWN'
               WHEN a.loan_age < 12 THEN '00-11'
               WHEN a.loan_age < 24 THEN '12-23'
               WHEN a.loan_age < 36 THEN '24-35'
               ELSE '36+'
           END AS loan_age_band
    FROM adverse a
    JOIN loan l ON l.loan_id = a.loan_id
    WHERE a.event_number = 1
)
SELECT vintage_year, loan_age_band, COUNT(*) AS first_d90plus_loans
FROM aged
GROUP BY vintage_year, loan_age_band
ORDER BY vintage_year, loan_age_band

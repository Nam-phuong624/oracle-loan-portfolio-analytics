-- Câu hỏi: Tỷ trọng dư nợ D90+ theo lứa thay đổi thế nào giữa tháng 12/2009 và tháng 12/2019?
WITH snapshots AS (
    SELECT l.vintage_year, m.period,
           SUM(CASE WHEN m.delinq_months >= 3 OR m.delinq_code = 'RA'
                    THEN m.current_upb ELSE 0 END) / SUM(m.current_upb) AS d90plus_share
    FROM loan_month m
    JOIN loan l ON l.loan_id = m.loan_id
    LEFT JOIN loan_termination t ON t.loan_id = m.loan_id
    WHERE m.period IN (DATE '2009-12-01', DATE '2019-12-01') AND m.current_upb > 0
      AND (m.delinq_months IS NOT NULL OR m.delinq_code = 'RA')
      AND (t.zero_balance_date IS NULL OR t.zero_balance_date > m.period)
    GROUP BY l.vintage_year, m.period
), endpoints AS (
    SELECT vintage_year, period, COUNT(*) OVER (PARTITION BY vintage_year) AS periods_present,
           FIRST_VALUE(d90plus_share) OVER (
               PARTITION BY vintage_year ORDER BY period
               ROWS BETWEEN UNBOUNDED PRECEDING AND UNBOUNDED FOLLOWING
           ) AS first_share,
           LAST_VALUE(d90plus_share) OVER (
               PARTITION BY vintage_year ORDER BY period
               ROWS BETWEEN UNBOUNDED PRECEDING AND UNBOUNDED FOLLOWING
           ) AS last_share
    FROM snapshots
)
SELECT vintage_year, ROUND(first_share, 8) AS share_dec_2009, ROUND(last_share, 8) AS share_dec_2019,
       ROUND(100 * (last_share - first_share), 6) AS change_pp
FROM endpoints
WHERE periods_present = 2 AND period = DATE '2009-12-01'
ORDER BY vintage_year

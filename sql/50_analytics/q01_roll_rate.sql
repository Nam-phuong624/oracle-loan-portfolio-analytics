-- Câu hỏi: Các khoản đang có dư nợ năm 2009 chuyển sang nhóm nào vào tháng kế tiếp?
WITH history AS (
    SELECT loan_id, period, current_upb,
           CASE
               WHEN delinq_months = 0 THEN 'CUR'
               WHEN delinq_months = 1 THEN 'D30'
               WHEN delinq_months = 2 THEN 'D60'
               WHEN delinq_months = 3 THEN 'D90'
               WHEN delinq_months >= 4 OR delinq_code = 'RA' THEN 'D120P'
               ELSE 'OTHER'
           END AS bucket
    FROM loan_month
    WHERE period >= DATE '2009-01-01' AND period < DATE '2010-02-01'
), sequenced AS (
    SELECT h.*,
           LEAD(period) OVER (PARTITION BY loan_id ORDER BY period) AS next_period,
           LEAD(bucket) OVER (PARTITION BY loan_id ORDER BY period) AS next_bucket
    FROM history h
), transitions AS (
    SELECT s.period, s.bucket AS from_bucket,
           CASE
               WHEN t.zero_balance_date = ADD_MONTHS(s.period, 1) THEN
                   CASE
                       WHEN t.zero_balance_code IN ('01', '16') THEN 'PAID'
                       WHEN t.zero_balance_code IN ('02', '03', '09', '15') THEN 'LOSS'
                       ELSE 'OTHER'
                   END
               WHEN s.next_period = ADD_MONTHS(s.period, 1) THEN s.next_bucket
               ELSE 'NO_OBSERVATION'
           END AS to_bucket
    FROM sequenced s
    LEFT JOIN loan_termination t ON t.loan_id = s.loan_id
    WHERE s.period < DATE '2010-01-01' AND s.current_upb > 0 AND s.bucket <> 'OTHER'
      AND (t.zero_balance_date IS NULL OR t.zero_balance_date > s.period)
), counts AS (
    SELECT period, from_bucket, to_bucket, COUNT(*) AS loans
    FROM transitions
    GROUP BY period, from_bucket, to_bucket
)
SELECT period, from_bucket, to_bucket, loans,
       ROUND(RATIO_TO_REPORT(loans) OVER (PARTITION BY period, from_bucket), 8) AS roll_rate
FROM counts
ORDER BY period, from_bucket, to_bucket

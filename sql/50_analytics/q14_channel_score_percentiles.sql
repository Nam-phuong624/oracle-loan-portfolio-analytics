-- Câu hỏi: Phân vị điểm tín dụng khác nhau thế nào giữa các kênh giải ngân?
SELECT COALESCE(TRIM(channel), 'UNKNOWN') AS channel, COUNT(*) AS scored_loans,
       ROUND(PERCENTILE_CONT(0.10) WITHIN GROUP (ORDER BY credit_score), 2) AS score_p10,
       ROUND(PERCENTILE_CONT(0.50) WITHIN GROUP (ORDER BY credit_score), 2) AS score_p50,
       ROUND(PERCENTILE_CONT(0.90) WITHIN GROUP (ORDER BY credit_score), 2) AS score_p90
FROM loan
WHERE credit_score IS NOT NULL
GROUP BY channel
ORDER BY channel

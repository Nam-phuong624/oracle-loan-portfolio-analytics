-- Câu hỏi: Điểm tín dụng và dư nợ giải ngân phân bố ra sao qua mười nhóm điểm trong từng lứa?
WITH scored AS (
    SELECT vintage_year, credit_score, orig_upb,
           NTILE(10) OVER (PARTITION BY vintage_year ORDER BY credit_score, loan_seq_no) AS score_decile
    FROM loan
    WHERE credit_score IS NOT NULL
)
SELECT vintage_year, score_decile, COUNT(*) AS loans,
       MIN(credit_score) AS min_score, MAX(credit_score) AS max_score,
       SUM(orig_upb) AS orig_upb_usd
FROM scored
GROUP BY vintage_year, score_decile
ORDER BY vintage_year, score_decile

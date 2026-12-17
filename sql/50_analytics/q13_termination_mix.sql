-- Câu hỏi: Lý do dư nợ về 0 chiếm tỷ trọng bao nhiêu theo năm kết thúc khoản vay?
WITH terminations AS (
    SELECT EXTRACT(YEAR FROM zero_balance_date) AS termination_year,
           zero_balance_code, COUNT(*) AS loans
    FROM loan_termination
    GROUP BY EXTRACT(YEAR FROM zero_balance_date), zero_balance_code
)
SELECT t.termination_year, t.zero_balance_code, r.description AS reason, t.loans,
       ROUND(RATIO_TO_REPORT(t.loans) OVER (PARTITION BY t.termination_year), 8) AS loan_share
FROM terminations t
JOIN ref_zero_balance r ON r.zero_balance_code = t.zero_balance_code
ORDER BY t.termination_year, t.loans DESC, t.zero_balance_code

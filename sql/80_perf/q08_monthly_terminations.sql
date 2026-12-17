-- Số khoản kết thúc và dư nợ ghi giảm theo mã tất toán trong một tháng
SELECT /*+ GATHER_PLAN_STATISTICS */ zero_balance_code, COUNT(*) AS loans, SUM(removal_upb) AS removal_upb
FROM loan_termination
WHERE zero_balance_date = DATE '2009-12-01'
GROUP BY zero_balance_code
ORDER BY zero_balance_code;

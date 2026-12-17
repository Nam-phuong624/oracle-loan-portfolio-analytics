-- Độ phủ và điểm tín dụng trung bình của nhóm đến kỳ trả đầu tiên trong tháng
SELECT /*+ GATHER_PLAN_STATISTICS */ COUNT(*) AS loans, COUNT(credit_score) AS scored_loans,
       AVG(credit_score) AS avg_credit_score
FROM loan
WHERE TRUNC(first_payment_date, 'MM') = DATE '2009-07-01';

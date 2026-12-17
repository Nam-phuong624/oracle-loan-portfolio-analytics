-- Phân bổ chuyển nhóm của các khoản D60 trong một tháng
SELECT /*+ GATHER_PLAN_STATISTICS */ to_bucket, loan_count, rate
FROM mart_roll_rate
WHERE period = DATE '2009-12-01' AND from_bucket = 'D60'
ORDER BY to_bucket;

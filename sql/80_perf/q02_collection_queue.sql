-- Hai mươi hồ sơ chờ xử lý có hạng cao nhất trong kỳ thu nợ
SELECT /*+ GATHER_PLAN_STATISTICS */ priority_rank, loan_id, strategy_code, expected_loss
FROM collection_queue
WHERE period = DATE '2008-06-01' AND status = 'PENDING'
ORDER BY priority_rank
FETCH FIRST 20 ROWS ONLY;

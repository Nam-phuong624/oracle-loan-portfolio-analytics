-- Tra cứu thông tin giải ngân theo mã khoản vay
SELECT /*+ GATHER_PLAN_STATISTICS */ loan_id, vintage_year, property_state, orig_upb
FROM loan
WHERE loan_seq_no = :loan_seq_no;

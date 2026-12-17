-- Số khoản và tổng số tiền giải ngân theo lứa tại bang California
SELECT /*+ GATHER_PLAN_STATISTICS */ vintage_year, COUNT(*) AS loans, SUM(orig_upb) AS orig_upb
FROM loan
WHERE property_state = 'CA' AND vintage_year BETWEEN 2008 AND 2010
GROUP BY vintage_year
ORDER BY vintage_year;

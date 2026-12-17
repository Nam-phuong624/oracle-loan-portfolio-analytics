-- EAD và ECL của các khoản stage 3 trong kịch bản cơ sở
SELECT /*+ GATHER_PLAN_STATISTICS */ COUNT(*) AS loans, SUM(ead) AS ead, SUM(ecl) AS ecl
FROM ecl_loan
WHERE period = DATE '2009-12-01' AND scenario_code = 'BASE' AND stage = 3;

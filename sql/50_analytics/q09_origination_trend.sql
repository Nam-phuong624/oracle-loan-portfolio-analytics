-- Câu hỏi: Dư nợ giải ngân theo lứa và lũy kế thay đổi ra sao trong mẫu đã nạp?
WITH annual AS (
    SELECT vintage_year, COUNT(*) AS loans, SUM(orig_upb) AS orig_upb_usd
    FROM loan
    GROUP BY vintage_year
), trend AS (
    SELECT a.*,
           SUM(orig_upb_usd) OVER (ORDER BY vintage_year ROWS BETWEEN UNBOUNDED PRECEDING
                                 AND CURRENT ROW) AS cumulative_orig_upb_usd,
           LAG(vintage_year) OVER (ORDER BY vintage_year) AS previous_year,
           LAG(orig_upb_usd) OVER (ORDER BY vintage_year) AS previous_orig_upb_usd
    FROM annual a
)
SELECT vintage_year, loans, orig_upb_usd, cumulative_orig_upb_usd,
       CASE WHEN previous_year = vintage_year - 1 THEN
           ROUND((orig_upb_usd - previous_orig_upb_usd) / NULLIF(previous_orig_upb_usd, 0), 8)
       END AS yoy_growth
FROM trend
ORDER BY vintage_year

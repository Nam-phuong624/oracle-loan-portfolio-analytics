-- Câu hỏi: Từng kênh đóng góp bao nhiêu khoản và dư nợ giải ngân theo lứa và toàn mẫu?
SELECT CASE WHEN GROUPING(vintage_year) = 1 THEN 'ALL' ELSE TO_CHAR(vintage_year) END AS vintage,
       CASE WHEN GROUPING(channel) = 1 THEN 'ALL' ELSE COALESCE(TRIM(channel), 'UNKNOWN') END AS channel,
       COUNT(*) AS loans, SUM(orig_upb) AS orig_upb_usd
FROM loan l
GROUP BY GROUPING SETS ((vintage_year, channel), (vintage_year), (channel), ())
ORDER BY GROUPING(vintage_year), vintage_year, GROUPING(l.channel), l.channel

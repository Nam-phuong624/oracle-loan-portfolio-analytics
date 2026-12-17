-- Câu hỏi: Bao nhiêu dư nợ giải ngân nằm ở các nhóm DTI và LTV cao trong mẫu?
WITH segments AS (
    SELECT CASE
               WHEN orig_dti IS NULL THEN 'UNKNOWN'
               WHEN orig_dti <= 36 THEN 'LE_36'
               WHEN orig_dti <= 43 THEN '37_43'
               ELSE 'GT_43'
           END AS dti_band,
           CASE
               WHEN orig_ltv IS NULL THEN 'UNKNOWN'
               WHEN orig_ltv <= 80 THEN 'LE_80'
               WHEN orig_ltv <= 95 THEN '81_95'
               ELSE 'GT_95'
           END AS ltv_band,
           orig_upb
    FROM loan
), balances AS (
    SELECT dti_band, ltv_band, COUNT(*) AS loans, SUM(orig_upb) AS orig_upb_usd
    FROM segments
    GROUP BY dti_band, ltv_band
)
SELECT dti_band, ltv_band, loans, orig_upb_usd,
       ROUND(RATIO_TO_REPORT(orig_upb_usd) OVER (), 8) AS orig_upb_share
FROM balances
ORDER BY orig_upb_usd DESC, dti_band, ltv_band

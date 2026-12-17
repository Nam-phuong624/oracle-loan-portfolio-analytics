-- Câu hỏi: Bang nào đứng đầu về tổng tổn thất ròng và tỷ lệ tổn thất trên dư nợ khi kết thúc?
WITH by_state AS (
    SELECT COALESCE(TRIM(l.property_state), 'UNKNOWN') AS property_state,
           COUNT(*) AS loans_with_loss_value,
           SUM(x.actual_loss) AS net_loss_usd,
           COUNT(CASE WHEN t.removal_upb > 0 THEN 1 END) AS loans_with_positive_removal_upb,
           SUM(CASE WHEN t.removal_upb > 0 THEN x.actual_loss END) AS paired_loss_usd,
           SUM(CASE WHEN t.removal_upb > 0 THEN t.removal_upb END) AS paired_removal_upb_usd
    FROM loan_loss x
    JOIN loan l ON l.loan_id = x.loan_id
    JOIN loan_termination t ON t.loss_eligible_loan_id = x.loan_id
    WHERE x.actual_loss IS NOT NULL
    GROUP BY COALESCE(TRIM(l.property_state), 'UNKNOWN')
)
SELECT property_state, loans_with_loss_value, net_loss_usd, loans_with_positive_removal_upb,
       paired_loss_usd, paired_removal_upb_usd, ROUND(severity, 8) AS loss_severity,
       DENSE_RANK() OVER (ORDER BY net_loss_usd DESC) AS loss_rank,
       CASE WHEN severity IS NOT NULL THEN
           DENSE_RANK() OVER (ORDER BY severity DESC NULLS LAST)
       END AS severity_rank
FROM (
    SELECT s.*, paired_loss_usd / NULLIF(paired_removal_upb_usd, 0) AS severity
    FROM by_state s
)
ORDER BY loss_rank, property_state

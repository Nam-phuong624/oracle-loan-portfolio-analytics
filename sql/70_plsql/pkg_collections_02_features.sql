CREATE OR REPLACE VIEW v_collection_observation AS
SELECT m.period, m.loan_id,
       CASE WHEN m.delinq_code = 'RA' THEN 6 ELSE LEAST(m.delinq_months, 6) END AS delinquency,
       COALESCE(CASE WHEN p1.delinq_code = 'RA' THEN 6 ELSE LEAST(p1.delinq_months, 6) END,
                CASE WHEN m.delinq_code = 'RA' THEN 6 ELSE LEAST(m.delinq_months, 6) END)
           AS prior_delinquency,
       GREATEST(
           CASE WHEN m.delinq_code = 'RA' THEN 6 ELSE LEAST(m.delinq_months, 6) END,
           COALESCE(CASE WHEN p1.delinq_code = 'RA' THEN 6 ELSE LEAST(p1.delinq_months, 6) END, 0),
           COALESCE(CASE WHEN p2.delinq_code = 'RA' THEN 6 ELSE LEAST(p2.delinq_months, 6) END, 0)
       ) AS recent_peak,
       (700 - COALESCE(l.credit_score, 700)) / 100 AS credit_risk,
       (LEAST(COALESCE(m.eltv, NULLIF(l.orig_ltv, 0), 100), 250) - 100) / 50 AS leverage,
       LEAST(GREATEST(COALESCE(m.loan_age, 0), 0), 360) / 12 AS age_years,
       CASE WHEN m.mod_flag IN ('Y', 'P') THEN 1 ELSE 0 END AS modified,
       CASE WHEN p1.delinq_months IS NULL AND NVL(p1.delinq_code, 'XX') <> 'RA'
            THEN 1 ELSE 0 END AS missing_prior,
       CASE
           WHEN t.loss_eligible_loan_id IS NOT NULL
             AND t.zero_balance_date <= ADD_MONTHS(m.period, 6) THEN 1
           WHEN EXISTS (
               SELECT 1 FROM loan_month f
               WHERE f.loan_id = m.loan_id
                 AND f.period BETWEEN ADD_MONTHS(m.period, 1) AND ADD_MONTHS(m.period, 6)
                 AND (t.zero_balance_date IS NULL OR f.period < t.zero_balance_date)
                 AND (f.delinq_code = 'RA' OR f.delinq_months >= 3)
           ) THEN 1
           ELSE 0
       END AS outcome_d90_6m
FROM loan_month m
JOIN loan l ON l.loan_id = m.loan_id
LEFT JOIN loan_termination t ON t.loan_id = m.loan_id
LEFT JOIN loan_month p1 ON p1.loan_id = m.loan_id AND p1.period = ADD_MONTHS(m.period, -1)
LEFT JOIN loan_month p2 ON p2.loan_id = m.loan_id AND p2.period = ADD_MONTHS(m.period, -2)
WHERE (m.delinq_months >= 0 OR m.delinq_code = 'RA')
  AND (t.zero_balance_date IS NULL OR t.zero_balance_date > m.period);

CREATE OR REPLACE VIEW V_LOAN_MONTH_BUCKET AS
SELECT m.loan_id, m.period, m.current_upb, m.loan_age, m.mod_flag, m.payment_deferral_flag,
       CASE
           WHEN m.period >= t.zero_balance_date THEN
               CASE
                   WHEN t.zero_balance_code IN ('01', '16') THEN 'PAID'
                   WHEN t.zero_balance_code IN ('02', '03', '09', '15') THEN 'LOSS'
                   ELSE 'OTHER'
               END
           WHEN m.delinq_months = 0 THEN 'CUR'
           WHEN m.delinq_months = 1 THEN 'D30'
           WHEN m.delinq_months = 2 THEN 'D60'
           WHEN m.delinq_months = 3 THEN 'D90'
           WHEN m.delinq_months >= 4 OR m.delinq_code = 'RA' THEN 'D120P'
           ELSE 'OTHER'
       END AS bucket
FROM loan_month m
LEFT JOIN loan_termination t ON t.loan_id = m.loan_id;

CREATE OR REPLACE VIEW V_VINTAGE_LOAN AS
SELECT l.vintage_year, l.loan_id, MAX(m.loan_age) AS last_age,
       MIN(CASE WHEN m.bucket IN ('D90', 'D120P') THEN m.loan_age END) AS first_d90_age
FROM loan l
JOIN V_LOAN_MONTH_BUCKET m ON m.loan_id = l.loan_id
WHERE m.loan_age >= 0
GROUP BY l.vintage_year, l.loan_id;

CREATE OR REPLACE VIEW V_MART_LOSS_SEVERITY AS
SELECT CASE
           WHEN GROUPING(l.vintage_year) = 0 THEN 'VINTAGE'
           WHEN GROUPING(l.property_state) = 0 THEN 'STATE'
           ELSE 'PORTFOLIO'
       END AS segment_type,
       CASE
           WHEN GROUPING(l.vintage_year) = 0 THEN TO_CHAR(l.vintage_year, 'FM0000')
           WHEN GROUPING(l.property_state) = 0 THEN COALESCE(TRIM(l.property_state), 'UNKNOWN')
           ELSE 'ALL'
       END AS segment_value,
       COUNT(*) AS loans, SUM(x.actual_loss) AS net_loss,
       SUM(t.removal_upb) AS removal_upb,
       SUM(x.actual_loss) / SUM(t.removal_upb) AS severity
FROM loan_loss x
JOIN loan_termination t ON t.loss_eligible_loan_id = x.loan_id
JOIN loan l ON l.loan_id = x.loan_id
WHERE x.actual_loss IS NOT NULL AND t.removal_upb > 0
GROUP BY GROUPING SETS ((), (l.property_state), (l.vintage_year))
HAVING COUNT(*) > 0;

CREATE OR REPLACE VIEW V_WORKOUT_OUTCOME AS
WITH first_treatment AS (
    SELECT m.loan_id, MIN(m.period) AS treatment_period,
           MIN(CASE WHEN m.mod_flag = 'Y' THEN 1 ELSE 0 END)
               KEEP (DENSE_RANK FIRST ORDER BY m.period) AS modification,
           MIN(CASE WHEN m.payment_deferral_flag = 'C' THEN 1 ELSE 0 END)
               KEEP (DENSE_RANK FIRST ORDER BY m.period) AS deferral
    FROM loan_month m
    LEFT JOIN loan_termination t ON t.loan_id = m.loan_id
    WHERE (m.mod_flag = 'Y' OR m.payment_deferral_flag = 'C')
      AND (t.zero_balance_date IS NULL OR t.zero_balance_date > m.period)
    GROUP BY m.loan_id
), windows AS (
    SELECT f.loan_id, f.treatment_period, ADD_MONTHS(f.treatment_period, 12) AS horizon,
           CASE
               WHEN f.modification = 1 AND f.deferral = 1 THEN 'BOTH'
               WHEN f.modification = 1 THEN 'MODIFICATION'
               ELSE 'DEFERRAL'
           END AS treatment,
           t.zero_balance_date,
           CASE WHEN t.zero_balance_code IN ('02', '03', '09', '15')
                THEN t.zero_balance_date END AS loss_date
    FROM first_treatment f
    LEFT JOIN loan_termination t ON t.loan_id = f.loan_id
)
SELECT w.loan_id, w.treatment_period, w.treatment,
       CASE
           WHEN w.loss_date <= w.horizon
             OR COUNT(CASE WHEN m.bucket IN ('D90', 'D120P') THEN 1 END) > 0 THEN 1
           WHEN COUNT(CASE WHEN m.bucket IN ('CUR', 'D30', 'D60') THEN 1 END) =
                CASE WHEN w.zero_balance_date <= w.horizon
                     THEN MONTHS_BETWEEN(w.zero_balance_date, w.treatment_period) - 1
                     ELSE 12 END THEN 0
       END AS redefaulted
FROM windows w
LEFT JOIN V_LOAN_MONTH_BUCKET m
    ON m.loan_id = w.loan_id
   AND m.period > w.treatment_period AND m.period <= w.horizon
   AND (w.zero_balance_date IS NULL OR m.period < w.zero_balance_date)
GROUP BY w.loan_id, w.treatment_period, w.treatment, w.horizon,
         w.zero_balance_date, w.loss_date;

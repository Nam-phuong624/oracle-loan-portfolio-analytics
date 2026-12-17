-- Câu hỏi: Các chuỗi quá hạn liên tiếp từ hai tháng trở lên thường kéo dài bao lâu trong giai đoạn 2008–2010?
WITH late_history AS (
    SELECT m.loan_id, m.period
    FROM loan_month m
    LEFT JOIN loan_termination t ON t.loan_id = m.loan_id
    WHERE m.period >= DATE '2008-01-01' AND m.period < DATE '2011-01-01'
      AND m.current_upb > 0 AND (m.delinq_months > 0 OR m.delinq_code = 'RA')
      AND (t.zero_balance_date IS NULL OR t.zero_balance_date > m.period)
), streaks AS (
    SELECT loan_id, streak_start, streak_months
    FROM late_history MATCH_RECOGNIZE (
        PARTITION BY loan_id
        ORDER BY period
        MEASURES first(first_late.period) AS streak_start, COUNT(*) AS streak_months
        ONE ROW PER MATCH
        AFTER MATCH SKIP PAST LAST ROW
        PATTERN (first_late next_late+)
        DEFINE next_late AS next_late.period = ADD_MONTHS(PREV(next_late.period), 1)
    )
)
SELECT EXTRACT(YEAR FROM streak_start) AS start_year, streak_months,
       COUNT(*) AS streak_count, COUNT(DISTINCT loan_id) AS loans
FROM streaks
GROUP BY EXTRACT(YEAR FROM streak_start), streak_months
ORDER BY start_year, streak_months

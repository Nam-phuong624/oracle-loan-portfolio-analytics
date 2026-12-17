-- Số hồ sơ và dư nợ D90 trở lên hoặc REO ghi nhận trong tháng
SELECT /*+ GATHER_PLAN_STATISTICS */ COUNT(*) AS loans,
       SUM(CASE WHEN delinq_code = 'RA'
                  OR TO_NUMBER(delinq_code DEFAULT NULL ON CONVERSION ERROR) >= 3 THEN current_upb END) AS upb
-- Chọn phân vùng theo giá trị khóa thay vì tham chiếu tên phân vùng Oracle tự sinh.
FROM loan_month PARTITION FOR (DATE '2009-12-01')
WHERE CASE WHEN delinq_code = 'RA'
             OR TO_NUMBER(delinq_code DEFAULT NULL ON CONVERSION ERROR) >= 3 THEN period END = DATE '2009-12-01';

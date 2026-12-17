# Đối chiếu Oracle SQL và T-SQL

Các ví dụ T-SQL dùng cú pháp SQL Server. Khi chuyển truy vấn, giữ nguyên kỳ quan sát, mẫu số, quy tắc xử lý `NULL` và thứ tự khi các giá trị bằng nhau.

| Thao tác | Oracle SQL | T-SQL | Lưu ý khi chuyển |
| --- | --- | --- | --- |
| Literal ngày | `DATE '2009-01-01'` | `DATEFROMPARTS(2009, 1, 1)` | Hai biểu thức tạo cùng mốc đầu ngày. `DATE` của Oracle lưu được cả giờ, phút và giây. |
| Cắt về đầu tháng | `TRUNC(period, 'MM')` | `DATETRUNC(month, period)` | `DATETRUNC` có từ SQL Server 2022. Có thể dùng `DATEFROMPARTS(YEAR(period), MONTH(period), 1)` cho các phiên bản cũ hơn. |
| Dịch tháng | `ADD_MONTHS(period, 1)` | `DATEADD(month, 1, period)` | Các truy vấn dùng ngày đầu tháng. Với ngày cuối tháng, hai hàm có thể cho kết quả khác khi tháng đích dài hơn. |
| Lấy năm | `EXTRACT(YEAR FROM period)` | `YEAR(period)` hoặc `DATEPART(year, period)` | Dùng trong báo cáo cơ cấu tháng 12 và phân bố kết thúc khoản vay. |
| Dòng kế tiếp, dòng trước | `LEAD(x) OVER (...)`, `LAG(x) OVER (...)` | Cùng cú pháp | So sánh ngày của hai dòng với mốc cách nhau một tháng để nhận diện khoảng trống. |
| Chọn một dòng mỗi khoản | `ROW_NUMBER() OVER (PARTITION BY loan_id ORDER BY period)` | Cùng cú pháp | Dùng thêm khóa phân định nếu `period` có thể trùng trong một khoản. |
| Xếp đồng hạng | `DENSE_RANK() OVER (ORDER BY net_loss_usd DESC)` | Cùng cú pháp | Giá trị bằng nhau cùng hạng và hạng sau liền mạch. Với `NULLS LAST`, dùng `ORDER BY CASE WHEN x IS NULL THEN 1 ELSE 0 END, x DESC` trong T-SQL. |
| Chia 10 nhóm gần đều | `NTILE(10) OVER (ORDER BY credit_score, loan_seq_no)` | Cùng cú pháp | Khóa phụ giữ thứ tự ổn định. Có thể chia các khoản cùng điểm vào hai nhóm. |
| Lũy kế | `SUM(x) OVER (ORDER BY y ROWS UNBOUNDED PRECEDING)` | Cùng cú pháp | Chỉ rõ `ROWS` và thứ tự ổn định để lũy kế từng dòng. |
| Giá trị đầu và cuối phân vùng | `FIRST_VALUE(x)`, `LAST_VALUE(x)` với `ROWS BETWEEN UNBOUNDED PRECEDING AND UNBOUNDED FOLLOWING` | Cùng cú pháp | Mở khung đến cuối phân vùng để mọi dòng nhận cùng giá trị cuối. |
| Tỷ trọng | `RATIO_TO_REPORT(x) OVER (PARTITION BY k)` | `CAST(x AS decimal(28, 8)) / NULLIF(SUM(x) OVER (PARTITION BY k), 0)` | Ép kiểu số thập phân nếu tử số và mẫu số là số nguyên. Chọn precision đủ cho dữ liệu thực tế. |
| Phân vị nội suy | `PERCENTILE_CONT(0.5) WITHIN GROUP (ORDER BY score)` theo `GROUP BY channel` | `PERCENTILE_CONT(0.5) WITHIN GROUP (ORDER BY score) OVER (PARTITION BY channel)` | T-SQL trả về phân vị trên từng dòng. Chọn `DISTINCT channel, percentile` ở lớp ngoài để giữ một dòng mỗi kênh. |
| Lịch bằng CTE đệ quy | `WITH calendar(period) AS (...)`, phần neo dùng `FROM dual` | `;WITH calendar(period) AS (...)`, phần neo có thể là `SELECT DATEFROMPARTS(...)` | Dùng `UNION ALL` và điều kiện kết thúc. SQL Server mặc định giới hạn 100 mức, có thể đặt `OPTION (MAXRECURSION n)` ở câu SELECT ngoài. |
| Chuỗi tháng liên tiếp | `MATCH_RECOGNIZE` với `PATTERN` và `PREV` | Dùng `LAG(period)`, đánh dấu đầu chuỗi rồi dùng `SUM` lũy kế để tạo mã chuỗi | Sau khi chọn các dòng quá hạn, mở chuỗi mới ở dòng đầu hoặc khi kỳ hiện tại khác tháng ngay sau kỳ trước. Gom theo khoản và mã chuỗi, giữ nhóm có từ hai dòng. |
| Xoay nhóm trạng thái thành cột | `PIVOT (COUNT(*) FOR bucket IN ('CUR' AS cur_loans, ...))` | `PIVOT (COUNT(bucket) FOR bucket IN ([CUR], ...)) AS p` | Với T-SQL, đổi tên cột ở `SELECT` ngoài. Chỉ đưa chiều nhóm và cột cần xoay vào đầu vào để giữ đúng cấp tổng hợp. |
| Tổng phụ theo nhiều chiều | `GROUP BY GROUPING SETS ((vintage_year, channel), (vintage_year), (channel), ())` | Cùng cú pháp | `GROUPING(channel)` phân biệt tổng hợp mọi kênh với mã kênh bị thiếu. |

Tham khảo cách khai báo cửa sổ, pattern và phép tổng hợp theo chiều. [Oracle SQL SELECT](https://docs.oracle.com/en/database/oracle/oracle-database/26/sqlrf/SELECT.html), [Oracle SQL Pattern Matching](https://docs.oracle.com/en/database/oracle/oracle-database/26/dwhsg/sql-pattern-matching-data-warehouses.html), [Oracle RATIO_TO_REPORT](https://docs.oracle.com/en/database/oracle/oracle-database/26/sqlrf/RATIO_TO_REPORT.html)

Tham khảo cú pháp tương ứng trong SQL Server. [CTE đệ quy](https://learn.microsoft.com/en-us/sql/t-sql/queries/recursive-common-table-expression-transact-sql), [PERCENTILE_CONT](https://learn.microsoft.com/en-us/sql/t-sql/functions/percentile-cont-transact-sql), [PIVOT](https://learn.microsoft.com/en-us/sql/t-sql/queries/from-using-pivot-and-unpivot), [GROUP BY](https://learn.microsoft.com/en-us/sql/t-sql/queries/select-group-by-transact-sql)

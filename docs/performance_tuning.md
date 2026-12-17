# Đọc execution plan và tối ưu index

## Cách đo

Chạy `python -m credit_sql.perf` bằng tài khoản `CREDIT_APP` sau khi đã nạp dữ liệu, tạo mart và tính ECL. Đo khi không có phiên ETL hoặc làm mới mart. Chương trình tạo index từ [01_indexes.sql](../sql/80_perf/01_indexes.sql), chạy lần lượt khi các index mới ở trạng thái `INVISIBLE` rồi `VISIBLE` và để chúng ở trạng thái `VISIBLE` khi chạy thành công. Mỗi truy vấn dùng cùng SQL và tham số, đọc hết kết quả hai lần ở mỗi trạng thái rồi đối chiếu tập kết quả trước và sau. [Oracle Database, quản lý index](https://docs.oracle.com/en/database/oracle/oracle-database/26/admin/managing-indexes.html)

Hint `GATHER_PLAN_STATISTICS` ghi số liệu runtime. Sau lần chạy thứ hai, chương trình lưu `DBMS_XPLAN.DISPLAY_CURSOR(NULL, NULL, 'ALLSTATS LAST')`. Buffer gets là tổng nhất quán và hiện hành tại nút gốc của cursor trong `V$SQL_PLAN_STATISTICS_ALL`. Thời gian cũng lấy ở nút gốc và đổi từ micro giây sang mili giây. Ưu tiên buffer gets vì thời gian vẫn dao động theo cache và tải máy. [Oracle Database, DBMS_XPLAN](https://docs.oracle.com/en/database/oracle/oracle-database/26/arpls/DBMS_XPLAN.html) · [Oracle Database, V$SQL_PLAN_STATISTICS_ALL](https://docs.oracle.com/en/database/oracle/oracle-database/26/refrn/V-SQL_PLAN_STATISTICS_ALL.html)

## Kết quả

Năm trên tám truy vấn giảm từ **69,52 đến 1.301,29 lần** về buffer gets. Năm index chiếm **158,94 MiB**, đưa tổng segment của schema lên **7,54 GiB**. Số đo từng lượt và đường dẫn đến 16 plan nằm trong [benchmark.json](../reports/perf/benchmark.json).

| Truy vấn | Buffer gets trước → sau | Trước ÷ sau | Đường truy cập sau khi bật index |
| --- | ---: | ---: | --- |
| `q01_loan_lookup` | 4 → 4 | 1,00× | `UQ_LOAN_SEQ_NO` dùng `INDEX UNIQUE SCAN`, sau đó đọc thông tin giải ngân qua ROWID. |
| `q02_collection_queue` | 5 → 5 | 1,00× | `UQ_COL_QUEUE_RANK` đọc theo kỳ và hạng, `COUNT STOPKEY` dừng sau 20 hồ sơ chờ xử lý. |
| `q03_monthly_d90_reo` | 2.016 → 29 | 69,52× | `PARTITION RANGE SINGLE` và `INDEX RANGE SCAN` trên `IX_LM_D90_REO_MONTH_UPB`. |
| `q04_roll_rate` | 5 → 5 | 1,00× | `PK_MART_ROLL_RATE` tìm theo tháng và nhóm xuất phát D60. |
| `q05_state_originations` | 22.122 → 58 | 381,41× | `IX_LOAN_STATE_VINTAGE_UPB` tìm theo bang và khoảng lứa, đồng thời cung cấp số tiền giải ngân để tổng hợp. |
| `q06_first_payment_scores` | 22.122 → 17 | 1.301,29× | `IX_LOAN_FIRST_PAY_MONTH` tìm theo `TRUNC(FIRST_PAYMENT_DATE, 'MM')` và đọc điểm tín dụng ngay trong index. |
| `q07_stage3_ecl` | 7.756 → 45 | 172,36× | `IX_ECL_PERIOD_STAGE_AMOUNTS` thu hẹp theo kỳ, kịch bản và stage, rồi cung cấp EAD và ECL. |
| `q08_monthly_terminations` | 1.847 → 17 | 108,65× | `IX_LT_MONTH_CODE_UPB` tìm theo tháng, cung cấp mã tất toán và dư nợ ghi giảm. |

## Phân tích plan

Trong [plan trước](../reports/perf/q03_monthly_d90_reo_before.txt) của truy vấn D90/REO, `PARTITION FOR` giới hạn việc quét bảng ở đúng phân vùng tháng 12/2009. Index local lưu tháng và dư nợ qua biểu thức `CASE`. Hai biểu thức trả về `NULL` ngoài nhóm D90/REO, nên B-tree bỏ qua những dòng đó. [Plan sau](../reports/perf/q03_monthly_d90_reo_after.txt) vẫn đọc một phân vùng và lấy cả số hồ sơ lẫn dư nợ từ index. [Oracle Database, quản lý index](https://docs.oracle.com/en/database/oracle/oracle-database/26/admin/managing-indexes.html)

Ở bốn phép tổng hợp còn lại được cải thiện, Oracle chuyển từ `TABLE ACCESS FULL` sang `INDEX RANGE SCAN`. Cột lọc dẫn đầu khóa index và cột tổng hợp nằm trong cùng khóa, nên plan sau có thể tính kết quả ngay từ index. Đối chiếu các cặp plan trong [benchmark.json](../reports/perf/benchmark.json).

## Phạm vi và chi phí

Kết quả áp dụng cho các kỳ, giá trị lọc và dữ liệu mẫu Freddie Mac trong phép đo. Truy vấn rộng hơn có thể dùng đường truy cập khác. Index bổ sung làm tăng dung lượng và lượng ghi khi nạp dữ liệu hoặc làm mới bảng ECL. Phép đo tập trung vào truy vấn đọc.

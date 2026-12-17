# Kiểm tra chất lượng dữ liệu

## Kết quả trên dữ liệu đã nạp

Lần chạy 21 ghi kết quả cho đủ 15 quy tắc, gồm 5 quy tắc cửa sổ. Phạm vi gồm 1.325.000 hồ sơ giải ngân, 35.438.657 dòng lịch sử tháng, 474.799 hồ sơ tất toán và 17.625 hồ sơ tổn thất. Cả 3 quy tắc mức `ERROR` đều có số đếm bằng 0. [Số liệu Oracle của lần chạy 21](../reports/metrics/data_quality.json)

Ba cảnh báo có số đếm cao nhất là tuổi khoản vay lệch số tháng thực tế (18.046 dòng), dư nợ tăng qua ngưỡng (6.464 dòng) và quá hạn tăng hơn một tháng giữa hai kỳ liền nhau (5.499 dòng). [Số đếm theo quy tắc](../reports/metrics/data_quality.json)

## Cách chạy

Sau khi nạp dữ liệu vào `CREDIT_APP`, chạy các lệnh sau từ thư mục dự án với môi trường Python đã kích hoạt.

```sh
python -m credit_sql.dq install
python -m credit_sql.dq run
```

`install` tạo đối tượng Oracle và cập nhật danh mục `DQ_RULE`. `run` gọi `PKG_DQ.RUN_ALL` trong giao dịch `SERIALIZABLE` để đọc cùng một ảnh chụp dữ liệu. Mỗi quy tắc ghi một dòng vào `DQ_RESULT`, kể cả khi số dòng bị gắn cờ bằng 0. Khi một câu SQL lỗi, Oracle hủy toàn bộ kết quả của lần chạy. Khi gọi package trực tiếp, phiên gọi quyết định `COMMIT` hoặc `ROLLBACK`.

```sql
SELECT rule_id, severity, failed_rows, checked_at
FROM dq_result
WHERE run_id = (SELECT MAX(run_id) FROM dq_result)
ORDER BY failed_rows DESC, rule_id;
```

`DQ_RULE.CHECK_SQL` chứa câu `SELECT` trả về một số đếm nguyên không âm và nhận một bind số `:loan_id`. Package truyền `NULL` để kiểm toàn bộ dữ liệu. Để kiểm một khoản vay riêng mà không ghi kết quả vào lịch sử, dùng câu sau.

```sql
SELECT pkg_dq.check_loan('MONTH_GAP', :loan_id) FROM dual;
```

## Quy tắc

Các quy tắc cửa sổ dùng `LAG` theo `LOAN_ID` và sắp xếp theo tháng. Với số dư và quá hạn, phép so sánh chỉ áp dụng cho hai tháng liền nhau. Với giá trị đầu vào thiếu, quy tắc chỉ đếm những dòng có đủ dữ liệu để xác định điều kiện.

| Quy tắc | Mức | Dòng được đếm | Số đếm |
|---|---|---|---:|
| `MONTH_GAP` | WARN | Dòng tháng xuất hiện sau ít nhất một tháng trống trong chuỗi đã quan sát. Mỗi khoảng trống được đếm một lần tại dòng sau nó. | 145 |
| `UPB_GROWTH` | WARN | Dòng tháng có dư nợ tăng đồng thời trên 5% và trên 1.000 USD so với tháng liền trước có dư nợ dương. Bỏ qua điều chỉnh khoản vay hoặc hoãn thanh toán ghi nhận trong kỳ (`MOD_FLAG = 'Y'` hoặc `PAYMENT_DEFERRAL_FLAG = 'C'`). | 6.464 |
| `DELINQ_JUMP` | WARN | Dòng tháng tăng hơn một tháng quá hạn so với tháng liền trước. Chỉ so sánh hai kỳ có mã quá hạn dạng số. | 5.499 |
| `LOAN_AGE_STEP` | WARN | Dòng tháng có chênh lệch tuổi khoản vay khác số tháng lịch thực tế kể từ dòng trước, kể cả qua khoảng trống. | 18.046 |
| `LAST_PAID_REGRESSION` | WARN | Dòng tháng có ngày đến hạn của kỳ trả gần nhất sớm hơn giá trị ghi ở dòng trước. | 0 |
| `MONTH_AFTER_TERMINATION` | WARN | Dòng tháng có kỳ báo cáo muộn hơn tháng dư nợ về 0. | 5 |
| `LOSS_WRONG_CODE` | ERROR | Hồ sơ tổn thất thiếu hồ sơ tất toán đi kèm hoặc có mã ngoài `02`, `03`, `09`, `15`. | 0 |
| `LOSS_RECORD_MISSING` | ERROR | Hồ sơ tất toán mã `02`, `03`, `09` hoặc `15` thiếu dòng tương ứng trong `LOAN_LOSS`. | 0 |
| `MATURITY_BEFORE_FIRST_PAY` | ERROR | Hồ sơ giải ngân có tháng đáo hạn sớm hơn tháng trả đầu tiên. | 0 |
| `LTV_ABOVE_CLTV` | WARN | Hồ sơ giải ngân có LTV lớn hơn CLTV khi có cả hai tỷ lệ. | 0 |
| `LAST_PAID_AFTER_PERIOD` | WARN | Dòng tháng có kỳ trả gần nhất muộn hơn kỳ báo cáo. | 4.237 |
| `UPB_COMPONENT_MISMATCH` | WARN | Dòng tháng có tổng dư nợ chịu lãi và không chịu lãi lệch quá 0,01 USD so với dư nợ hiện tại, khi đủ hai thành phần. | 1 |
| `UPB_COMPONENT_NEGATIVE` | WARN | Dòng tháng có ít nhất một thành phần dư nợ âm. | 0 |
| `PAID_WITH_UPB` | WARN | Hồ sơ tất toán mã `01` hoặc `16` có dư nợ dương trên dòng báo cáo đúng tháng hiệu lực. | 5 |
| `TERMINATION_BEFORE_FIRST_PAY` | WARN | Hồ sơ tất toán có tháng dư nợ về 0 sớm hơn tháng trả đầu tiên. | 326 |

Nguồn số đếm trong bảng là [kết quả Oracle theo quy tắc](../reports/metrics/data_quality.json).

## Phạm vi và cách đọc

Số đếm tính theo dòng trong từng quy tắc. Một khoản vay có thể xuất hiện ở nhiều kỳ và một dòng có thể bị gắn cờ bởi nhiều quy tắc. Cờ `WARN` dùng để rà soát các trường hợp có thể liên quan đến chỉnh sửa kỳ báo cáo, thay đổi dư nợ hoặc chênh lệch thời điểm cập nhật hồ sơ. Ngưỡng tăng dư nợ do dự án chọn để ưu tiên rà soát.

Hồ sơ giải ngân bao phủ các lứa đã tải của bản mẫu Freddie Mac cho vay mua nhà tại Mỹ. Kiểm tra lịch sử, tất toán và tổn thất dựa trên dữ liệu các lứa 2003–2012 đã nạp. Năm 2017 thiếu trong dữ liệu tải về. [Phạm vi nạp theo lứa](../reports/metrics/etl_profile.json)

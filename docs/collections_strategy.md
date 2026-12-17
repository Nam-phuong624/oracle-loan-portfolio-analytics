# Điểm hành vi và hàng đợi thu nợ

## Chấm điểm

`PKG_COLLECTIONS.REFRESH_PERIOD` chấm điểm các khoản vay mua nhà ở Mỹ còn hoạt động tại đầu tháng, thuộc nhóm từ CUR đến D120P, gồm cả REO. Tiêu chí sự kiện là có D90, D120P hoặc kết thúc với mã tổn thất trong các tháng P+1 đến P+6. Ngày kết thúc khoản vay được xét ngay cả khi thiếu dòng lịch sử tháng đó. Trạng thái quá hạn khi bắt đầu tháng P chỉ là đầu vào của mô hình.

Hồi quy logistic dùng số tháng quá hạn hiện tại, kỳ trước và mức cao nhất trong ba kỳ, điểm tín dụng lúc giải ngân, ELTV, tuổi khoản vay và cờ tái cơ cấu. Số tháng quá hạn được chặn ở 6, với REO quy về 6. Khi thiếu trạng thái kỳ trước, mô hình dùng trạng thái hiện tại và một cờ báo thiếu. ELTV thiếu thì dùng LTV lúc giải ngân hoặc 100% nếu cả hai giá trị đều thiếu, riêng chính sách xếp hàng vẫn nhận biết ELTV thiếu. Điểm tín dụng thiếu được điền 700. Python chuẩn hóa các biến khi huấn luyện và lưu hệ số theo thang đo gốc vào `COLLECTION_MODEL`. PL/SQL chọn mô hình gần nhất có cửa sổ nhãn kết thúc chậm nhất vào kỳ chấm điểm.

Nhãn lưu `NULL` khi dữ liệu danh mục chưa đi tới tháng P+6. Với kỳ đã qua mốc này, khoản thiếu lịch sử và chưa ghi nhận sự kiện nhận nhãn 0. Quy ước này có thể làm thấp tần suất sự kiện quan sát được. Điểm AUC bao gồm cả các khoản đã quá hạn nặng tại tháng P.

## Backtest

| Kỳ chấm điểm | Kỳ huấn luyện | Khoản được chấm | Sự kiện quan sát | AUC | Brier score | Khoản trong hàng đợi |
| --- | --- | ---: | ---: | ---: | ---: | ---: |
| 2008-06 | 2007-06 | 210.087 | 3.613 | 0,9357 | 0,00950 | 1.850 |
| 2016-06 | 2015-06 | 133.237 | 2.877 | 0,9799 | 0,00691 | 1.850 |

AUC đo khả năng xếp hạng khoản có sự kiện cao hơn khoản không ghi nhận sự kiện. Brier score là sai số bình phương trung bình của xác suất dự báo. Số liệu lấy từ điểm đã lưu trong Oracle. [Kết quả backtest](../reports/metrics/collections_backtest.json)

## Hàng đợi

Xét quy tắc theo thứ tự trong bảng. Năng lực là số khoản tối đa mỗi kỳ lưu trong `COLLECTION_CAPACITY`.

| Chiến lược | Điều kiện | Năng lực |
| --- | --- | ---: |
| `SPECIALIST` | D90 trở lên hoặc REO, kèm ELTV từ 100% hoặc thiếu ELTV | 100 |
| `WORKOUT` | D60 trở lên, REO hoặc PD từ 30% | 250 |
| `CONTACT` | D30 hoặc PD từ 10% | 500 |
| `MONITOR` | Các khoản còn lại | 1.000 |

Tổn thất kỳ vọng dùng để xếp hạng bằng PD sáu tháng × dư nợ hiện tại × LGD giả định 35%. Mỗi nhóm giữ các khoản có tổn thất kỳ vọng cao nhất trong giới hạn năng lực. Các khoản cùng tổn thất được xếp theo PD giảm dần rồi mã khoản vay tăng dần. Thứ tự toàn hàng đợi bắt đầu từ 1. Hai kỳ backtest đều dùng hết năng lực của bốn nhóm. [Số khoản theo chiến lược](../reports/metrics/collections_backtest.json)

Đây là mô phỏng chính sách thu nợ trên dữ liệu Freddie Mac. Bộ dữ liệu thiếu kết quả của từng hành động thu nợ, nên backtest đánh giá điểm rủi ro và chưa đo được hiệu quả của các chiến lược.

## Triển khai và vận hành

```powershell
.\.venv\Scripts\python -m credit_sql.collections install
.\.venv\Scripts\python -m credit_sql.collections backtest
```

Để chấm một kỳ cụ thể, gọi `PKG_COLLECTIONS.REFRESH_PERIOD` với ngày đầu tháng và commit giao dịch khi đã kiểm tra kết quả. Chạy lại thay thế điểm của kỳ và tạo lại hàng đợi nếu chưa có thay đổi trạng thái. Khi hàng đợi đã bắt đầu xử lý, danh sách, thứ hạng và mức tổn thất tại lúc giao việc được giữ theo bản chụp ban đầu. Trigger ghi trạng thái cũ, trạng thái mới, tài khoản và thời điểm vào `COLLECTION_QUEUE_AUDIT` trong cùng giao dịch.

`JOB_COLLECTIONS_MONTHLY` được cấu hình lúc 02:00 ngày 5 hằng tháng để chấm tháng liền trước nếu kỳ đó có dữ liệu. Job mặc định tắt. Khi bật, job tự commit kỳ xử lý thành công. Nếu cần bổ sung nhãn cho một kỳ cũ, gọi lại `REFRESH_PERIOD` sau khi có đủ cửa sổ theo dõi.

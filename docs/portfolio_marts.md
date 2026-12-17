# Data mart danh mục và thu nợ

Các bảng tổng hợp dùng lịch sử theo tháng của mẫu Freddie Mac Single-Family. Lịch sử theo dõi trên Oracle bao phủ các lứa giải ngân 2003–2012. Tệp mẫu của lứa 2017 bị trùng lứa 2016 nên bộ dữ liệu tải về thiếu lứa 2017.

## Nhóm trạng thái

Khi có bản ghi kết thúc và tháng đang xét bằng hoặc sau ngày kết thúc, mã 01/16 thuộc `PAID`, 02/03/09/15 thuộc `LOSS`, các mã còn lại thuộc `OTHER`. Những dòng trước ngày kết thúc dùng số tháng quá hạn.

| Nhóm | Tình trạng trước ngày kết thúc |
| --- | --- |
| `CUR` | 0 tháng quá hạn |
| `D30` | 1 tháng quá hạn |
| `D60` | 2 tháng quá hạn |
| `D90` | 3 tháng quá hạn |
| `D120P` | Từ 4 tháng quá hạn hoặc mã `RA` (REO) |
| `OTHER` | Trạng thái chưa xác định, gồm mã `XX` |

## Cách tính

| Bảng | Định nghĩa |
| --- | --- |
| `MART_PORTFOLIO_MONTH` | Mỗi dòng là một tháng và nhóm trạng thái. Đếm các khoản có bản ghi trong tháng và cộng dư nợ gốc thực tế bằng USD. |
| `MART_ROLL_RATE` | Mỗi dòng là một tháng, nhóm xuất phát và nhóm đích. Mẫu số gồm mọi khoản thuộc nhóm xuất phát `CUR` đến `D120P`. Dùng đúng tháng lịch kế tiếp để xác định nhóm đích. Khoản thiếu dòng tháng đó vào `OTHER`, kể cả khi đã có ngày kết thúc. Tháng cuối của dữ liệu cũng dùng quy tắc này. |
| `MART_VINTAGE` | Mỗi dòng là một lứa giải ngân và tuổi khoản vay từ 0 đến tuổi lớn nhất quan sát được trong lứa. Mẫu số cố định gồm những khoản trong lứa có ít nhất một dòng với tuổi từ 0 trở lên. Tử số đếm số khoản lần đầu quan sát ở `D90` hoặc `D120P` tại tuổi đang xét hoặc sớm hơn. |
| `MART_LOSS_SEVERITY` | Tổng `ACTUAL_LOSS` chia tổng `REMOVAL_UPB` trên cùng tập khoản có giá trị tổn thất và dư nợ khi kết thúc dương. Giữ dấu nguồn. Giá trị dương là tổn thất ròng, giá trị âm là phần thu hồi ròng. Bảng lưu cả tử số và mẫu số theo danh mục, bang và lứa. |
| `MART_WORKOUT` | Mỗi khoản được xếp theo lần đầu quan sát thấy điều chỉnh trong kỳ (`MOD_FLAG = 'Y'`) hoặc hoãn thanh toán trong kỳ (`PAYMENT_DEFERRAL_FLAG = 'C'`) trước khi kết thúc. Hai hình thức cùng tháng thuộc `BOTH`. |

Trong mart tái cơ cấu, kết quả dương khi khoản được ghi nhận ở `D90` hoặc `D120P`, hoặc kết thúc với mã tổn thất trong các tháng từ 1 đến 12 sau kỳ xử lý. Khoản vẫn quá hạn nặng sau kỳ xử lý cũng được tính. Kết quả bằng 0 cần có trạng thái `CUR`, `D30` hoặc `D60` ở tất cả các tháng cần theo dõi. Khi khoản kết thúc sớm với mã ngoài nhóm tổn thất, chỉ cần đủ các tháng trước kỳ kết thúc. Các ca chưa xác định được kết quả nằm trong `TREATED_LOANS` và được loại khỏi mẫu số `LOANS`.

## Kết quả trên dữ liệu đã nạp

Danh mục có 35.438.657 dòng lịch sử trong 282 tháng, từ tháng 01/2003 đến tháng 06/2026. Tháng 12/2009 ghi nhận 234.941 khoản với tổng dư nợ 37,87 tỷ USD. Tháng 12/2019 ghi nhận 78.590 khoản với tổng dư nợ 9,42 tỷ USD. [Báo cáo Oracle](../reports/metrics/portfolio_marts.json)

| Chỉ tiêu | Kết quả |
| --- | --- |
| Chuyển từ `D30` sang `D60` trong tháng kế tiếp | 18,26% tại tháng xuất phát 06/2008 và 14,39% tại tháng 06/2015. |
| Từng chạm `D90` hoặc `D120P` đến tuổi 60 tháng | Lứa 2007 có tỷ lệ cao nhất trong 10 lứa, với 6.804/50.000 khoản (13,61%). Lứa 2012 ghi nhận 697/50.000 khoản (1,39%). |
| Tỷ lệ tổn thất ròng của danh mục | 46,43% trên 16.408 khoản đủ điều kiện. Tổn thất ròng 1,296 tỷ USD trên 2,792 tỷ USD dư nợ khi kết thúc. |
| Tái quá hạn trong 12 tháng | Điều chỉnh khoản vay có 2.643/12.303 ca (21,48%). Hoãn thanh toán có 249/2.101 ca (11,85%). Có 36 ca chưa đủ dữ liệu xác định kết quả trong hai nhóm. |

Nguồn số liệu của bảng là các phần `roll_rate`, `vintage_at_60_months`, `loss_severity` và `workout` trong [báo cáo Oracle](../reports/metrics/portfolio_marts.json).

## Phạm vi diễn giải

Vintage đo quá hạn nặng đã quan sát theo tuổi khoản vay. Khoảng trống trong lịch sử, khoản kết thúc sớm và các lứa có thời gian theo dõi khác nhau ảnh hưởng đến mức độ so sánh. Tỷ lệ sau tái cơ cấu mô tả kết quả quan sát trên mẫu khoản vay mua nhà Mỹ. Nhóm khách hàng và độ đầy đủ của theo dõi có thể khác theo hình thức xử lý.

## Làm mới

```powershell
.\.venv\Scripts\python.exe -m credit_sql.marts install
.\.venv\Scripts\python.exe -m credit_sql.marts refresh
```

Runner gọi `PKG_MARTS.REFRESH_ALL` trong `CREDIT_APP`, chốt cùng lúc năm bảng rồi ghi báo cáo tổng hợp. Thủ tục giữ ổn định bảng nguồn bằng khóa trong lúc tính toán. Khi gọi thủ tục trực tiếp, caller xác nhận giao dịch bằng `COMMIT` hoặc `ROLLBACK`. Với một lần sửa lịch sử tháng P, có thể tính lại hai mart theo tháng bằng `PKG_MARTS.REFRESH_MONTH` cho P và tháng trước P. Để cập nhật cả ba mart còn lại, chạy làm mới toàn bộ.

# Danh mục truy vấn phân tích khoản vay

Chạy lệnh sau từ thư mục dự án sau khi nạp dữ liệu và cấu hình kết nối `CREDIT_APP`.

```sh
python -m credit_sql.analytics
```

Các câu SQL chạy trong một giao dịch chỉ đọc, dùng cùng một ảnh chụp dữ liệu Oracle. Mỗi câu xuất một CSV UTF-8 dưới `reports/analytics/`. Tên cột lấy từ Oracle. Ô trống biểu thị `NULL`, tiền tính theo USD và tỷ trọng lưu dưới dạng số từ 0 đến 1 khi tử số là một phần của mẫu số. Mỗi file SQL cũng có thể chạy riêng trong SQL Developer.

## Phạm vi và quy ước

Dữ liệu là khoản vay mua nhà tại Mỹ trong bản mẫu Freddie Mac. Phân tích giải ngân dùng toàn bộ các lứa đã nạp. Lịch sử tháng, kết thúc khoản vay và tổn thất chỉ có cho các lứa 2003–2012. Năm 2017 thiếu trong dữ liệu giải ngân tải về. [Phạm vi nạp theo lứa](../reports/metrics/etl_profile.json)

Khoản đang hoạt động có dư nợ dương và tháng hiệu lực dư nợ về 0 nằm sau kỳ báo cáo hoặc chưa có. `CUR`, `D30`, `D60`, `D90` tương ứng với 0, 1, 2, 3 tháng quá hạn. `D120P` gồm từ 4 tháng quá hạn trở lên và mã `RA` (REO, bất động sản đã thuộc sở hữu sau xử lý). Nhóm phân tích `D90+` gộp `D90` và `D120P`. `XX` được xếp `OTHER` hoặc loại khỏi mẫu số khi chỉ xét các trạng thái xác định. [Hướng dẫn dữ liệu Freddie Mac](https://www.freddiemac.com/fmac-resources/research/pdf/user_guide.pdf)

## Truy vấn và kết quả

| SQL | Chỉ tiêu và cách đọc | Kết quả |
| --- | --- | --- |
| [q01_roll_rate.sql](../sql/50_analytics/q01_roll_rate.sql) | Chuyển nhóm từng tháng năm 2009. `LEAD` tìm dòng sau và kiểm tra liền tháng. Mẫu số là mọi khoản đang hoạt động có nhóm xác định tại kỳ gốc. Ưu tiên mã kết thúc có hiệu lực đúng tháng kế tiếp (`PAID` cho `01`, `16`, `LOSS` cho `02`, `03`, `09`, `15`, `OTHER` cho mã còn lại). Khi chưa kết thúc, `NO_OBSERVATION` là thiếu dòng tháng kế tiếp và `OTHER` gồm trạng thái chưa xác định. | [CSV](../reports/analytics/q01_roll_rate.csv) |
| [q02_self_cure.sql](../sql/50_analytics/q02_self_cure.sql) | Phục hồi về `CUR` theo tháng trong năm 2009. `LAG` xét hai kỳ liền nhau, khoản còn hoạt động và trạng thái xác định ở cả hai kỳ. `SELF_CURES` đếm lượt phục hồi không có cờ điều chỉnh, hoãn thanh toán hoặc kế hoạch hỗ trợ ghi nhận ở cả hai kỳ. Mẫu số là lượt quá hạn tại kỳ trước đủ điều kiện quan sát. | [CSV](../reports/analytics/q02_self_cure.csv) |
| [q03_delinquency_streaks.sql](../sql/50_analytics/q03_delinquency_streaks.sql) | Phân bố chuỗi từ hai tháng quá hạn hoặc `RA`, quan sát trong 2008–2010. `MATCH_RECOGNIZE` đếm mỗi chuỗi một lần và bắt đầu lại sau tháng thiếu, đúng hạn hoặc chưa xác định. Chuỗi có thể bị cắt tại biên thời gian. Một khoản có thể có nhiều chuỗi. | [CSV](../reports/analytics/q03_delinquency_streaks.csv) |
| [q04_state_loss_rank.sql](../sql/50_analytics/q04_state_loss_rank.sql) | Xếp hạng bang theo tổng `ACTUAL_LOSS` và severity. Giữ dấu nguồn, giá trị dương biểu thị tổn thất ròng. Severity dùng tổng tổn thất chia tổng `REMOVAL_UPB` trên cùng tập có dư nợ khi kết thúc dương và tổn thất được công bố. `DENSE_RANK` cho phép đồng hạng. | [CSV](../reports/analytics/q04_state_loss_rank.csv) |
| [q05_credit_deciles.sql](../sql/50_analytics/q05_credit_deciles.sql) | Chia gần đều các khoản có điểm tín dụng trong từng lứa bằng `NTILE(10)`. Khoản trùng điểm ở biên có thể thuộc hai nhóm khác nhau. Dùng mã hồ sơ để sắp thứ tự ổn định khi trùng điểm. | [CSV](../reports/analytics/q05_credit_deciles.csv) |
| [q06_state_upb_share.sql](../sql/50_analytics/q06_state_upb_share.sql) | Dư nợ đang hoạt động tháng 12/2019 theo bang. `RATIO_TO_REPORT` chia dư nợ của từng bang cho tổng dư nợ kỳ đó. | [CSV](../reports/analytics/q06_state_upb_share.csv) |
| [q07_year_end_buckets.sql](../sql/50_analytics/q07_year_end_buckets.sql) | `PIVOT` số khoản đang hoạt động theo nhóm quá hạn ở tháng 12 từng năm từ 2008 đến 2019. Các cột trạng thái có số đếm bằng 0 khi nhóm vắng mặt. | [CSV](../reports/analytics/q07_year_end_buckets.csv) |
| [q08_channel_rollup.sql](../sql/50_analytics/q08_channel_rollup.sql) | Số khoản và dư nợ giải ngân theo lứa và kênh. `GROUPING SETS` tạo chi tiết, tổng theo một chiều và tổng toàn mẫu. `ALL` là giá trị tổng hợp, `UNKNOWN` là thiếu mã kênh. | [CSV](../reports/analytics/q08_channel_rollup.csv) |
| [q09_origination_trend.sql](../sql/50_analytics/q09_origination_trend.sql) | Dư nợ giải ngân lũy kế qua các lứa có dữ liệu, dùng cửa sổ `ROWS`. Tăng trưởng năm chỉ tính khi có cả hai lứa liền năm. | [CSV](../reports/analytics/q09_origination_trend.csv) |
| [q10_monthly_d90_balance.sql](../sql/50_analytics/q10_monthly_d90_balance.sql) | CTE đệ quy tạo lịch năm 2009. Tỷ trọng `D90+` dùng dư nợ đang hoạt động có trạng thái xác định làm mẫu số. Tháng trống vẫn xuất hiện và tỷ trọng để trống khi mẫu số bằng 0. | [CSV](../reports/analytics/q10_monthly_d90_balance.csv) |
| [q11_vintage_risk_change.sql](../sql/50_analytics/q11_vintage_risk_change.sql) | `FIRST_VALUE` và `LAST_VALUE` so tỷ trọng dư nợ `D90+` giữa tháng 12/2009 và 12/2019 ở các lứa có mặt ở cả hai kỳ. `CHANGE_PP` là chênh lệch theo điểm phần trăm. Thành phần khoản còn hoạt động có thể khác nhau qua hai kỳ. | [CSV](../reports/analytics/q11_vintage_risk_change.csv) |
| [q12_first_d90_age.sql](../sql/50_analytics/q12_first_d90_age.sql) | `ROW_NUMBER` lấy lần `D90+` đầu tiên quan sát được khi khoản còn hoạt động. Đếm số khoản theo lứa và nhóm `LOAN_AGE` trong kỳ đó, tính theo tháng. | [CSV](../reports/analytics/q12_first_d90_age.csv) |
| [q13_termination_mix.sql](../sql/50_analytics/q13_termination_mix.sql) | Tỷ trọng từng mã dư nợ về 0 trong số hồ sơ kết thúc mỗi năm, kèm mô tả từ bảng tham chiếu. | [CSV](../reports/analytics/q13_termination_mix.csv) |
| [q14_channel_score_percentiles.sql](../sql/50_analytics/q14_channel_score_percentiles.sql) | P10, trung vị và P90 điểm tín dụng theo kênh trên các khoản có điểm. `PERCENTILE_CONT` nội suy nên kết quả có thể là số lẻ. | [CSV](../reports/analytics/q14_channel_score_percentiles.csv) |
| [q15_dti_ltv_segments.sql](../sql/50_analytics/q15_dti_ltv_segments.sql) | Số khoản và tỷ trọng dư nợ giải ngân theo nhóm tỷ lệ nợ trên thu nhập (`DTI`) và tỷ lệ khoản vay trên giá trị tài sản (`LTV`). Mẫu số gồm toàn bộ hồ sơ, kể cả nhóm `UNKNOWN`. | [CSV](../reports/analytics/q15_dti_ltv_segments.csv) |

## Kết quả trên dữ liệu đã nạp

- Tỷ trọng dư nợ `D90+` trong dư nợ có trạng thái xác định tăng từ 1,56% tháng 01/2009 lên 3,95% tháng 12/2009. Dư nợ `D90+` tương ứng tăng từ 576,28 triệu lên 1,50 tỷ USD. [Dư nợ theo tháng](../reports/analytics/q10_monthly_d90_balance.csv)
- Năm 2009 có 18.622 lượt về đúng hạn trên 124.803 lượt quá hạn đủ điều kiện quan sát. Trong đó 18.005 lượt không có cờ hỗ trợ ở hai kỳ, tương đương 14,43% mẫu số. Đây là dấu hiệu quan sát từ nguồn. [Phục hồi theo tháng](../reports/analytics/q02_self_cure.csv)
- California chiếm 15,55% dư nợ đang hoạt động tháng 12/2019. Florida đứng đầu về tổng tổn thất ròng đã công bố trong các lứa có lịch sử, với 216,11 triệu USD. Hai chỉ tiêu mô tả các tập khoản vay và thời kỳ khác nhau. [Dư nợ theo bang](../reports/analytics/q06_state_upb_share.csv), [Tổn thất theo bang](../reports/analytics/q04_state_loss_rank.csv)

# Dựng báo cáo danh mục trong Power BI Desktop

## 1. Triển khai và kết nối Oracle

1. Sau khi nạp dữ liệu và làm mới các mart, chạy `python -m credit_sql.reporting install` từ môi trường Python của dự án. Các view nằm trong schema `CREDIT_APP` và đọc dữ liệu hiện có. Chạy lại lệnh để cập nhật định nghĩa view.
2. Mở Power BI Desktop 64-bit. Dùng driver Oracle tích hợp cho **Import** nếu phiên bản đang dùng hỗ trợ. Nếu dùng driver ngoài, cài Oracle Client for Microsoft Tools (OCMT) 64-bit rồi mở lại Desktop. [Hướng dẫn connector Oracle của Microsoft](https://learn.microsoft.com/en-us/power-query/connectors/oracle-database)
3. Chọn **Home → Get data → Oracle database**. Nhập giá trị Easy Connect từ `ORACLE_DSN`, ví dụ `localhost:1521/FREEPDB1`, chọn **Import** rồi chọn xác thực **Database**. Đăng nhập bằng thông tin tài khoản ứng dụng trong `.env`.
4. Trong **Navigator**, mở `CREDIT_APP`, chọn tám view trong bảng dưới rồi chọn **Transform Data**. Giữ tên bảng nguyên như trong Oracle. Nếu Navigator thêm tiền tố `CREDIT_APP`, đổi tên truy vấn về tên view trước khi tạo measure.

| View | Mức chi tiết | Trường dùng trong báo cáo |
|---|---|---|
| `RPT_DIM_DATE` | Một ngày | `CALENDAR_DATE`, `MONTH_START`, `CALENDAR_YEAR` |
| `RPT_DIM_LOAN` | Một khoản vay | `LOAN_ID`, `VINTAGE_YEAR`, `PROPERTY_STATE`, `PROPERTY_TYPE`, `LOAN_PURPOSE` |
| `RPT_DIM_SCENARIO` | Một kịch bản | `SCENARIO_CODE`, `SCENARIO_ORDER`, `ROLL_FROM`, `ROLL_THROUGH`, `DESCRIPTION` |
| `RPT_FACT_PORTFOLIO_MONTH` | Một tháng và một bucket | `PERIOD`, `BUCKET`, `LOAN_COUNT`, `UPB` |
| `RPT_FACT_ROLL_RATE` | Một tháng xuất phát và một cặp bucket | `PERIOD`, `FROM_BUCKET`, `TO_BUCKET`, `LOAN_COUNT` |
| `RPT_FACT_VINTAGE` | Một lứa giải ngân và một tuổi khoản vay | `VINTAGE_YEAR`, `LOAN_AGE`, `LOANS`, `CUM_EVER_D90` |
| `RPT_FACT_LOSS` | Một khoản có tổn thất công bố và dư nợ khi kết thúc dương | `LOAN_ID`, `PERIOD`, `ZERO_BALANCE_CODE`, `ACTUAL_LOSS`, `REMOVAL_UPB` |
| `RPT_FACT_ECL` | Một kỳ, một kịch bản và một khoản | `PERIOD`, `SCENARIO_CODE`, `LOAN_ID`, `STAGE`, `PD_12M`, `LGD`, `EAD`, `ECL` |

## 2. Tạo mô hình và measure

1. Trong Power Query, dùng kiểu **Date** cho `CALENDAR_DATE`, `MONTH_START`, `PERIOD`, `ROLL_FROM`, `ROLL_THROUGH`. Dùng **Text** cho mã bucket, kịch bản, bang và mã kết thúc. Dùng **Whole Number** cho khóa khoản vay, năm, tuổi, stage, thứ tự kịch bản và các cột đếm. Dùng **Fixed Decimal Number** cho cột tiền USD và **Decimal Number** cho `PD_12M`, `LGD`. Chọn **Close & Apply**.
2. Trong **Model view**, rà các quan hệ Power BI tự dò. Tạo các quan hệ bên dưới và đặt **Active**, **One to many (1:*)**, **Single** từ chiều sang fact. Xóa quan hệ tự dò nằm ngoài danh sách. [Mô hình sao trong Power BI](https://learn.microsoft.com/power-bi/guidance/star-schema)

| Phía 1 | Phía nhiều |
|---|---|
| `RPT_DIM_DATE[CALENDAR_DATE]` | `RPT_FACT_PORTFOLIO_MONTH[PERIOD]` |
| `RPT_DIM_DATE[CALENDAR_DATE]` | `RPT_FACT_ROLL_RATE[PERIOD]` |
| `RPT_DIM_DATE[CALENDAR_DATE]` | `RPT_FACT_LOSS[PERIOD]` |
| `RPT_DIM_DATE[CALENDAR_DATE]` | `RPT_FACT_ECL[PERIOD]` |
| `RPT_DIM_LOAN[LOAN_ID]` | `RPT_FACT_LOSS[LOAN_ID]` |
| `RPT_DIM_LOAN[LOAN_ID]` | `RPT_FACT_ECL[LOAN_ID]` |
| `RPT_DIM_SCENARIO[SCENARIO_CODE]` | `RPT_FACT_ECL[SCENARIO_CODE]` |

3. Đánh dấu `RPT_DIM_DATE` là date table bằng `CALENDAR_DATE`. Định dạng `MONTH_START` thành `yyyy-MM` và dùng cột ngày trực tiếp khi đặt trên trục. Dùng **Sort by column** để sắp xếp `SCENARIO_CODE` theo `SCENARIO_ORDER`. Có thể ẩn khóa kỹ thuật sau khi nối.
4. Chọn một bảng trong **Data pane**, chọn **New measure** và dán từng công thức từ [measures.dax](measures.dax), theo thứ tự trong file. Giữ tên tiếng Việt của measure. Công thức dùng dấu phẩy làm dấu phân cách đối số theo thiết lập DAX mặc định. Định dạng tỷ lệ, mức độ tổn thất và PD theo phần trăm, tiền theo USD, hai measure kỳ theo `yyyy-MM`.
5. Dùng bộ lọc năm/tháng từ `RPT_DIM_DATE`. Trên trang vintage dùng `RPT_FACT_VINTAGE[VINTAGE_YEAR]` và `LOAN_AGE` vì trục là tuổi khoản vay. Bộ lọc bang và lứa từ `RPT_DIM_LOAN` áp dụng cho tổn thất và ECL. Kỳ trong fact tổn thất là tháng kết thúc khoản vay.

## 3. Dựng các trang

| Trang | Visual và trường |
|---|---|
| Danh mục | Đặt card `Kỳ danh mục`, `Số khoản theo kỳ`, `Dư nợ theo kỳ`, `Tỷ lệ khoản D90 trở lên`. Vẽ dư nợ theo `MONTH_START` và cơ cấu dư nợ theo `BUCKET`. Card và tổng dùng kỳ có dữ liệu mới nhất trong bộ lọc. Tỷ lệ D90 dùng số khoản D90 và D120P chia số khoản đang hoạt động. |
| Roll rate | Tạo matrix với hàng `FROM_BUCKET`, cột `TO_BUCKET`, giá trị `Tỷ lệ chuyển nhóm`. Dùng định dạng màu theo tỷ lệ và thêm `Số lượt chuyển nhóm` vào tooltip hoặc table đi kèm. Chọn tháng xuất phát bằng `MONTH_START`. Đọc mỗi hàng theo nhóm xuất phát và tắt hàng tổng cộng cuối matrix. |
| Vintage | Vẽ line chart với trục `LOAN_AGE` theo thứ tự tăng, legend `VINTAGE_YEAR`, giá trị `Tỷ lệ từng chạm D90`, tooltip `Số khoản trong lứa`. Đường thể hiện tỷ lệ lũy kế tại từng tuổi. |
| Tổn thất | Đặt card `Tổn thất ròng`, `Mức độ tổn thất`, `Số khoản có tổn thất công bố`. Vẽ mức độ tổn thất theo `PROPERTY_STATE`, thêm `Dư nợ khi kết thúc` vào tooltip và `VINTAGE_YEAR` từ chiều khoản vay vào slicer. |
| ECL | Chọn một kỳ đã tính và dùng clustered column chart với trục `STAGE`, legend `SCENARIO_CODE`, giá trị `Dự phòng ECL`. Đặt bảng so sánh theo `SCENARIO_CODE` với `Dư nợ EAD`, `Dự phòng ECL`, `Tỷ lệ ECL trên EAD`, `PD 12 tháng theo EAD`. Để dùng card, chọn một kịch bản bằng bộ lọc của visual và hiển thị thêm `Kỳ ECL`. |

- Roll rate gộp nhiều tháng theo tổng lượt chuyển chia tổng lượt xuất phát. Mẫu số của mỗi hàng bao gồm mọi nhóm đích. `OTHER` bao gồm trường hợp thiếu bản ghi tháng kế tiếp. Kiểm tra kỳ cuối trước khi diễn giải tỷ lệ `OTHER`.
- Vintage dùng mẫu số cố định của từng lứa. Measure trả trống khi ngữ cảnh chứa nhiều tuổi. Mức độ tổn thất giữ nguyên dấu nguồn và chia tổng tổn thất ròng cho tổng dư nợ khi kết thúc của cùng tập khoản.
- Khoản vay xuất hiện lại trong từng kịch bản ECL. Measure trả trống ở tổng nhiều kịch bản và dùng kỳ ECL mới nhất trong khoảng đã lọc. Các khoản ở từng stage dùng cùng kỳ chốt. ECL là mô hình giản lược. Xem [phương pháp dự phòng](../docs/provisioning.md).

## 4. Đối chiếu và làm mới

Chạy các truy vấn sau trong `CREDIT_APP`. So sánh tổng loss khi bỏ bộ lọc và chọn lại đúng kỳ của Oracle trên các visual còn lại.

```sql
SELECT PERIOD, SUM(LOAN_COUNT) AS LOANS, SUM(UPB) AS UPB
FROM RPT_FACT_PORTFOLIO_MONTH
WHERE PERIOD = (SELECT MAX(PERIOD) FROM RPT_FACT_PORTFOLIO_MONTH)
GROUP BY PERIOD;

SELECT TO_BUCKET, LOAN_COUNT,
       LOAN_COUNT / SUM(LOAN_COUNT) OVER () AS ROLL_RATE
FROM RPT_FACT_ROLL_RATE
WHERE PERIOD = DATE '2008-06-01' AND FROM_BUCKET = 'CUR';

SELECT VINTAGE_YEAR, CUM_EVER_D90 / NULLIF(LOANS, 0) AS CUM_RATE
FROM RPT_FACT_VINTAGE
WHERE LOAN_AGE = 60;

SELECT COUNT(*) AS LOANS, SUM(ACTUAL_LOSS) AS NET_LOSS,
       SUM(ACTUAL_LOSS) / NULLIF(SUM(REMOVAL_UPB), 0) AS SEVERITY
FROM RPT_FACT_LOSS;

SELECT PERIOD, SCENARIO_CODE, STAGE, SUM(EAD) AS EAD, SUM(ECL) AS ECL
FROM RPT_FACT_ECL
GROUP BY PERIOD, SCENARIO_CODE, STAGE
ORDER BY PERIOD, SCENARIO_CODE, STAGE;
```

Các kỳ và số liệu tham chiếu có trong [kết quả mart](../reports/metrics/portfolio_marts.json) và [kết quả dự phòng](../reports/metrics/provisioning.json). Sau khi dữ liệu Oracle được làm mới, chọn **Home → Refresh** để cập nhật bản Import.

Nguồn là mẫu khoản vay mua nhà Mỹ của Freddie Mac. Tệp tải về thiếu lứa giải ngân 2017 và lịch sử tháng được nạp cho các lứa theo cấu hình dự án. Lưu `.pbix` ở máy cá nhân vì bản Import chứa dữ liệu cấp khoản vay. Chỉ chia sẻ ảnh visual ở mức tổng hợp.

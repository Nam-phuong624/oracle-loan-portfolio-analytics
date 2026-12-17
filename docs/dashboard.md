# Dashboard danh mục cho vay trên Power BI

Báo cáo Power BI Project (`powerbi/F88Portfolio.pbip`) kết nối trực tiếp tới tám view `RPT_*` trong schema `CREDIT_APP` trên Oracle (`localhost:1521/FREEPDB1`) ở chế độ **Import**, sử dụng hai tham số Power Query (`OracleServer`, `OracleService`), bảy quan hệ sao một–nhiều và toàn bộ 20 measure trong [measures.dax](../powerbi/measures.dax).

> Bản `.pbix` đã nạp dữ liệu (`powerbi/F88Portfolio.pbix`) được giữ cục bộ theo điều khoản dữ liệu Freddie Mac; kho mã nguồn lưu định nghĩa TMDL/PBIR và bốn ảnh chụp tổng hợp dưới đây.

## 1. Tổng quan danh mục

Theo dõi quy mô danh mục qua 282 tháng lịch sử (01/2003–06/2026) gồm số khoản đang hoạt động, dư nợ gốc (`UPB`) và tỷ lệ quá hạn nghiêm trọng (`D90` và `D120P`). Tại kỳ chốt mới nhất (`2026-06`), danh mục có 25.508 khoản (25.227 khoản đang hoạt động), dư nợ 2,217 tỷ USD và tỷ lệ `D90+` đạt 0,77%.

- **Bộ lọc (Slicer)**: Năm báo cáo (`CALENDAR_YEAR`) và nhóm nợ (`BUCKET`).
- **Thẻ KPI**: `Kỳ danh mục`, `Số khoản theo kỳ`, `Dư nợ theo kỳ`, `Tỷ lệ khoản D90 trở lên`.
- **Biểu đồ**: Diễn biến dư nợ và số khoản theo tháng (`MONTH_START`) tách theo `BUCKET`, kèm cơ cấu dư nợ theo nhóm tại kỳ chốt.

![Trang 1 - Tổng quan danh mục](../reports/figures/powerbi_01_tong_quan.png)

## 2. Roll rate và thu nợ

Đánh giá động thái chuyển nhóm nợ giữa tháng `P` và tháng `P + 1` trên 34.964.269 lượt chuyển nhóm quan sát từ `RPT_FACT_ROLL_RATE`. Tỷ lệ tự khắc phục gộp toàn lịch sử (chuyển về `CUR` từ các nhóm quá hạn `D30`, `D60`, `D90`, `D120P`) đạt 16,86%; tỷ lệ chuyển xấu `D30 → D60` đạt 18,06%.

- **Bộ lọc (Slicer)**: Năm xuất phát (`CALENDAR_YEAR`) và tháng xuất phát (`MONTH_START`).
- **Thẻ KPI**: `Số lượt chuyển nhóm`, `Tỷ lệ tự khắc phục (Quá hạn -> CUR)`, `Tỷ lệ chuyển xấu D30 -> D60`.
- **Visual**: Ma trận chuyển nhóm (`FROM_BUCKET` × `TO_BUCKET`) hiển thị `Tỷ lệ chuyển nhóm` (tắt tổng cộng hàng/cột) và biểu đồ cột tỷ lệ tự khắc phục về `CUR` theo từng nhóm quá hạn xuất phát.
- **Lưu ý phạm vi**: Lớp view báo cáo `RPT_*` hiện tại phục vụ ma trận roll rate và khả năng tự khắc phục; hàng đợi thu nợ chi tiết được lưu ở bảng `COLLECTION_QUEUE` trong Oracle. [Chiến lược thu nợ](collections_strategy.md)

![Trang 2 - Roll rate và thu nợ](../reports/figures/powerbi_02_roll_rate.png)

## 3. Vintage và tổn thất

Theo dõi đường cong rủi ro tích lũy theo tuổi khoản vay (`LOAN_AGE`) cho 10 lứa giải ngân 2003–2012 (mỗi lứa 50.000 khoản vay mẫu) và đo mức độ tổn thất thực tế (`ACTUAL_LOSS / REMOVAL_UPB`) trên 16.408 khoản có tổn thất công bố (tổng tổn thất ròng 1,296 tỷ USD trên 2,792 tỷ USD dư nợ khi kết thúc, mức độ tổn thất bình quân 46,43%).

- **Bộ lọc (Slicer)**: Lứa giải ngân cho đường vintage (`RPT_FACT_VINTAGE[VINTAGE_YEAR]`) và lứa giải ngân theo chiều khoản vay (`RPT_DIM_LOAN[VINTAGE_YEAR]`).
- **Thẻ KPI**: `Số khoản có tổn thất công bố`, `Tổn thất ròng`, `Mức độ tổn thất`.
- **Biểu đồ**: Đường vintage `Tỷ lệ từng chạm D90` theo `LOAN_AGE` và `VINTAGE_YEAR`; mức độ tổn thất theo lứa giải ngân và theo bang (`PROPERTY_STATE`).

![Trang 3 - Vintage và tổn thất](../reports/figures/powerbi_03_vintage.png)

## 4. Dự phòng ECL

So sánh dự phòng tổn thất tín dụng dự kiến 12 tháng (`ECL`) theo ba stage (`1`, `2`, `3`) và ba kịch bản (`BASE`, `ADVERSE`, `SEVERE`) tại hai kỳ báo cáo `12/2009` (EAD 37,87 tỷ USD; ECL từ 795,66 triệu USD đến 1,107 tỷ USD) và `12/2019` (EAD 9,42 tỷ USD; ECL từ 113,11 triệu USD đến 186,68 triệu USD, tỷ lệ `ECL/EAD` kịch bản `BASE` đạt 1,20%).

- **Bộ lọc (Slicer)**: Kỳ báo cáo (`MONTH_START`) và kịch bản (`SCENARIO_CODE`).
- **Thẻ KPI** (lọc kịch bản `BASE`): `Kỳ ECL`, `Dư nợ EAD`, `Dự phòng ECL`, `Tỷ lệ ECL trên EAD`.
- **Visual**: Biểu đồ cột cụm `Dự phòng ECL` theo `STAGE` và kịch bản, biểu đồ so sánh ECL ba kịch bản tại hai kỳ báo cáo, và bảng tổng hợp `EAD`, `ECL`, `ECL/EAD`, `PD 12 tháng theo EAD`. [Phương pháp dự phòng](provisioning.md)

![Trang 4 - Dự phòng ECL](../reports/figures/powerbi_04_ecl.png)

## Hạn chế dữ liệu

- Mẫu Freddie Mac là dữ liệu khoản vay mua nhà tại Mỹ; tệp `sample_2017.zip` tải về bị trùng `sample_2016.zip` nên thiếu lứa giải ngân 2017.
- Dự phòng ECL là mô hình giản lược 12 tháng từ ma trận roll rate lịch sử, chưa bao gồm chiết khấu dòng tiền hay trọng số đa kịch bản theo IFRS 9 đầy đủ.

# Dự phòng ECL và kiểm tra sức chịu đựng

Mô hình ECL giản lược trên dữ liệu mẫu Freddie Mac cho các khoản vay mua nhà tại Mỹ. Mỗi kỳ lấy các khoản có `LOAN_MONTH.CURRENT_UPB > 0` và chưa tất toán đến đầu tháng báo cáo. `ECL_LOAN` lưu một dòng cho mỗi khoản đủ điều kiện trong từng kịch bản. Đơn vị tiền tệ là USD.

## Stage và xác suất vỡ nợ

| Stage | Trạng thái tại kỳ | PD 12 tháng |
| --- | --- | --- |
| 1 | Không quá hạn hoặc mã `XX` | Từ nhóm `CUR` |
| 2 | Quá hạn 1 hoặc 2 tháng | Từ nhóm `D30` hoặc `D60` tương ứng |
| 3 | Quá hạn từ 3 tháng hoặc mã `RA` | 100% |

Mỗi ô chuyển trạng thái lấy tổng `LOAN_COUNT` của cặp xuất phát–đích trong `MART_ROLL_RATE`, chia cho tổng số lượt từ cùng nhóm xuất phát trong cửa sổ. Cách tính này cho tháng nhiều quan sát trọng số lớn hơn. Mô hình áp dụng ma trận tháng của từng kịch bản 12 lần. Lần đầu chạm `D90`, `D120P` hoặc `LOSS` được tính là vỡ nợ và giữ nguyên đến cuối chân trời. `PAID` và `OTHER` kết thúc chuỗi với xác suất vỡ nợ bằng 0. `OTHER` có thể gồm các tháng thiếu quan sát, nên quy ước này có thể làm PD thấp đi. Với `XX` ở kỳ báo cáo, mô hình dùng PD của `CUR`.

| Kịch bản | Tháng xuất phát trong `STRESS_SCENARIO` | Mô tả |
| --- | --- | --- |
| BASE | 01/2013–12/2019 | Giai đoạn sau khủng hoảng |
| ADVERSE | 01/2008–12/2008 | Khủng hoảng nhà ở năm 2008 |
| SEVERE | 01/2009–12/2009 | Khủng hoảng nhà ở năm 2009 |

Ba cửa sổ dùng dữ liệu chuyển nhóm quan sát được và cố định cho các kỳ. PD có thể phản ánh cả thay đổi trong cơ cấu danh mục giữa các cửa sổ. Mẫu lịch sử tháng có quan sát trong năm 2017 từ các lứa đã nạp. Tệp của **lứa giải ngân 2017** bị thiếu trong gói tải về.

## LGD, EAD và ECL

- **LGD** bằng tổng `ACTUAL_LOSS` chia tổng `REMOVAL_UPB` trên cùng tập khoản đã kết thúc đến kỳ, có tổn thất được ghi nhận và `REMOVAL_UPB > 0`. Ước lượng theo lứa giải ngân, dùng danh mục nếu thiếu mẫu của lứa. Giữ nguyên dấu từng khoản tổn thất khi cộng và giới hạn tỷ lệ cuối trong khoảng 0–200%. Kỳ có dư nợ nhưng thiếu mẫu tổn thất của cả danh mục sẽ báo lỗi và giữ kết quả lần trước.
- **EAD** bằng `CURRENT_UPB` của khoản tại kỳ.
- **ECL** bằng `PD_12M × LGD × EAD`, làm tròn đến cent trên từng khoản rồi mới tổng hợp. Ba kịch bản dùng chung LGD và EAD, nên chênh lệch đến từ PD.

ECL ở đây là mô phỏng danh mục. Cửa sổ hiệu chỉnh có thể chứa tháng sau kỳ báo cáo. Thời điểm chốt LGD dựa trên ngày kết thúc khoản vay và có thể sớm hơn ngày tổn thất thực sự được ghi nhận. Mọi stage dùng chân trời 12 tháng. IFRS 9 đầy đủ còn yêu cầu đánh giá gia tăng đáng kể rủi ro tín dụng, ECL suốt đời khi áp dụng, chiết khấu dòng tiền và trọng số các kịch bản dự báo.

## Kết quả trên danh mục mẫu

| Kỳ | Số khoản mỗi kịch bản | BASE (triệu USD) | ADVERSE (triệu USD) | SEVERE (triệu USD) |
| --- | ---: | ---: | ---: | ---: |
| 12/2009 | 231.421 | 795,66 | 914,21 | 1.106,95 |
| 12/2019 | 77.538 | 113,11 | 140,61 | 186,68 |

[Kết quả truy vấn Oracle](../reports/metrics/provisioning.json)

## Chạy lại trên Oracle

Sau khi làm mới `MART_ROLL_RATE`, chạy với tài khoản `CREDIT_APP`.

```powershell
.venv\Scripts\python -m credit_sql.provisioning install
.venv\Scripts\python -m credit_sql.provisioning refresh
```

Lệnh `refresh` lấy các tháng từ `reporting_periods` trong `config/params.yaml`. `PKG_PROVISION.REFRESH_PERIOD` thay thế toàn bộ kết quả của kỳ được yêu cầu trong giao dịch do bên gọi quản lý. Lệnh Python commit các kỳ cùng lúc và xuất số khoản, EAD, ECL và khoảng PD theo stage và kịch bản. Trong báo cáo JSON, `stage: null` là tổng của kịch bản. [Kết quả truy vấn Oracle](../reports/metrics/provisioning.json)

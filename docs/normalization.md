# Chuẩn hóa mô hình khoản vay

Mô hình áp dụng cho mẫu khoản vay mua nhà tại Mỹ của Freddie Mac. Bản mẫu hiện có thiếu lứa giải ngân 2017. Từ điển mã theo [hướng dẫn dữ liệu Freddie Mac](https://www.freddiemac.com/fmac-resources/research/pdf/user_guide.pdf) và [thay đổi của Release 47](https://www.freddiemac.com/fmac-resources/research/pdf/disclosure-changes-summary.pdf).

## 1NF

Mỗi dòng `LOAN` biểu diễn một khoản vay, `LOAN_MONTH` biểu diễn một kỳ báo cáo của khoản vay, `LOAN_TERMINATION` biểu diễn sự kiện dư nợ về không và `LOAN_LOSS` biểu diễn số liệu tổn thất của khoản vay đủ điều kiện. Mỗi cột lưu một giá trị. Mỗi tháng thêm bằng một dòng mới. Ngày nguồn dạng `YYYYMM` được lưu dưới dạng `DATE` vào ngày đầu tháng và kiểm tra bằng `TRUNC(..., 'MM')`.

Mã phân loại giữ dạng ký tự để bảo toàn số 0 đầu mã, ví dụ `01`. Giá trị chỉ báo thiếu kiểu số, ví dụ `9999` cho điểm tín dụng và `999` cho ELTV, được quy về `NULL` khi nạp. `DELINQ_CODE` giữ mã công bố. Cột ảo `DELINQ_MONTHS` chuyển mã số sang số tháng và trả `NULL` cho `RA` hoặc `XX`. Câu lệnh nạp chỉ ghi `DELINQ_CODE`.

## 2NF

Khóa chính `(LOAN_ID, PERIOD)` xác định các số đo theo kỳ như dư nợ, quá hạn và đơn vị quản lý trong tháng. Thuộc tính tại giải ngân, ví dụ điểm tín dụng và lãi suất ban đầu, phụ thuộc vào `LOAN_ID` và nằm trong `LOAN`. Mã nguồn `LOAN_SEQ_NO` là khóa ứng viên duy nhất để đối chiếu tệp giải ngân với tệp lịch sử.

`LOAN_TERMINATION` và `LOAN_LOSS` có cùng cấp khoản vay và xuất hiện tùy sự kiện. Khóa chính dùng lại `LOAN_ID` để bảo đảm mỗi khoản có tối đa một dòng tại mỗi bảng. Dữ liệu nguồn có điều chỉnh dư nợ do phá sản ngoài kỳ mang mã dư nợ về không, nên `BANKRUPTCY_CRAMDOWN_COSTS` thuộc dòng báo cáo tháng. [Đối chiếu dữ liệu nguồn](../reports/metrics/schema_profile.json).

## 3NF

Nhãn của các mã phụ thuộc vào mã phân loại và được lưu trong `REF_*`. Chẳng hạn, `LOAN.PROPERTY_TYPE` tham chiếu `REF_PROPERTY_TYPE`, còn tên đơn vị quản lý phụ thuộc vào `SERVICER_ID` và nằm trong `REF_SERVICER`. Với mã địa lý, bên bán và đơn vị quản lý, quy trình nạp bổ sung giá trị phân biệt từ nguồn trước khi nạp các bảng khoản vay. Tên tổ chức giữ cách viết được công bố và có khóa `UNIQUE` trong từng bảng tham chiếu.

Mã kết thúc chỉ nằm ở `LOAN_TERMINATION`. Khóa ảo duy nhất `LOSS_ELIGIBLE_LOAN_ID` có giá trị cho các mã `02`, `03`, `09`, `15`. Khóa ngoại từ `LOAN_LOSS.LOAN_ID` bảo đảm có sự kiện đủ điều kiện và bảo vệ quan hệ khi mã kết thúc thay đổi. Nhóm quá hạn dùng cho phân tích được xác định theo tháng, dựa trên cả mã quá hạn và ngày kết thúc.

## Đánh đổi

- `LOAN_MONTH` chia partition theo tháng trên `PERIOD`. Oracle Free tại môi trường dự án đã tạo thêm partition khi chèn thử vào một tháng mới. Khóa chính và các index khóa ngoại của bảng tháng dùng index cục bộ. Truy vấn lọc trực tiếp trên `PERIOD` có thể giới hạn partition cần đọc. Truy vấn lịch sử theo `LOAN_ID` cần tra các partition liên quan. [Kết quả thử partition](../reports/metrics/schema_profile.json).
- Index B-tree bắt đầu bằng cột khóa ngoại. Các quan hệ con qua `LOAN_ID` dùng lại index khóa chính. Index hỗ trợ kiểm tra tham chiếu và truy vấn, đồng thời tăng dung lượng lưu trữ và chi phí ghi khi nạp lịch sử. Đánh giá dung lượng cần thực hiện trên dữ liệu đã nạp.
- `PRE_HARP_LOAN_SEQ_NO` giữ mã khoản vay trước tái cấp vốn. Khoản vay tiền nhiệm có thể nằm ngoài phạm vi bản mẫu nên lưu mã nguồn dưới dạng tham chiếu nghiệp vụ.
- Dư nợ, tổng chi phí và tổn thất lưu theo số Freddie Mac công bố để đối chiếu, kể cả khi nguồn làm tròn hoặc để trống. Các khoản thu hồi và tổn thất giữ nguyên dấu. Tổn thất dương biểu thị lỗ và tổn thất âm biểu thị khoản lãi. [Hướng dẫn dữ liệu Freddie Mac](https://www.freddiemac.com/fmac-resources/research/pdf/user_guide.pdf).

## Cài đặt

Sau khi cấu hình kết nối ứng dụng, chạy `python -m credit_sql.schema` bằng môi trường Python của dự án. Lệnh tạo bảng, index, gắn chú thích và thêm các mã tham chiếu cố định còn thiếu. Có thể chạy lại để bổ sung đối tượng hoặc mã cố định còn thiếu. [Sơ đồ và khóa](erd.md).

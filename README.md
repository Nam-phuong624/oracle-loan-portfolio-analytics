# Quản lý danh mục cho vay trên Oracle

## Bài toán

Theo dõi dư nợ và chuyển nhóm quá hạn theo tháng, so sánh các lứa giải ngân và đo tổn thất khi khoản vay kết thúc.
Oracle cũng lưu điểm rủi ro quá hạn trong sáu tháng, hàng đợi thu nợ theo năng lực xử lý và dự phòng ECL theo kịch bản.

## Dữ liệu

Freddie Mac Single-Family Loan-Level Dataset là dữ liệu khoản vay mua nhà tại Mỹ. Tệp `sample_orig_YYYY.txt` ghi thông tin
giải ngân, mỗi dòng một khoản vay. Tệp `sample_perf_YYYY.txt` ghi lịch sử theo tháng của từng khoản. Các tệp phân tách bằng
dấu `|`. Bản chạy này dùng dữ liệu giải ngân 1999–2026, với lứa 2026 chưa đủ năm, và lịch sử tháng của các lứa 2003–2012.
[Hồ sơ dữ liệu](docs/data_profile.md) · [Số dòng theo lứa](reports/metrics/data_profile.json)

## Thiết kế cơ sở dữ liệu

- Oracle đọc tệp nguồn qua external table. PL/SQL nạp theo lứa, ghi nhật ký và đối chiếu dòng đích với dòng bị từ chối.
  [Kiểm tra chất lượng](docs/data_quality.md)
- `LOAN` giữ thông tin giải ngân và tham chiếu bảng danh mục mã. `LOAN_MONTH` dùng khóa `(LOAN_ID, PERIOD)` và phân vùng
  theo tháng. `LOAN_TERMINATION` và `LOAN_LOSS` lưu thông tin kết thúc và tổn thất. [ERD](docs/erd.md) · [Chuẩn hóa](docs/normalization.md) · [Từ điển dữ liệu](docs/data_dictionary.md)
- Năm data mart tổng hợp danh mục, chuyển nhóm, lứa giải ngân, tổn thất và kết quả tái cơ cấu. Các view `RPT_*` phục vụ
  mô hình Power BI cùng bộ measure DAX. [Data mart](docs/portfolio_marts.md) · [Hướng dẫn Power BI](powerbi/BUILD_GUIDE.md)

## Cách chạy

Cài Oracle AI Database 26ai Free và Python 3.10 trở lên. Tải bản mẫu từ Freddie Mac, giải nén các tệp `sample_*.txt`
vào `data/freddie_mac/sample/` và cấp quyền đọc cho tài khoản dịch vụ Oracle. Chạy các lệnh từ thư mục gốc trên Windows.
[Freddie Mac Clarity Data Intelligence](https://claritydownload.fmapps.freddiemac.com/CRT/#/sflld)

```powershell
python -m venv .venv
.\.venv\Scripts\python -m pip install -r requirements.txt
.\.venv\Scripts\python -m pip install -e .
Copy-Item .env.example .env
```

Trong `.env`, điền mật khẩu cho `SYS` và `CREDIT_APP`, đặt `DATA_DIR_ABS` thành đường dẫn tuyệt đối đến thư mục mẫu và
kiểm tra `ORACLE_DSN` (mặc định `localhost:1521/FREEPDB1`). Lệnh `setup` dùng `SYSDBA` để tạo schema, cấp quyền và
đăng ký `FM_SAMPLE_DIR`. Nếu schema đã có, dùng mật khẩu hiện tại của `CREDIT_APP`. Các bước nạp và phân tích dùng tài khoản ứng dụng.

```powershell
.\.venv\Scripts\python -m credit_sql.db setup
.\.venv\Scripts\python -m credit_sql.db ping
.\.venv\Scripts\python -m credit_sql.staging
.\.venv\Scripts\python -m credit_sql.schema
.\.venv\Scripts\python -m credit_sql.etl
.\.venv\Scripts\python -m credit_sql.dq install
.\.venv\Scripts\python -m credit_sql.dq run
.\.venv\Scripts\python -m credit_sql.marts install
.\.venv\Scripts\python -m credit_sql.marts refresh
.\.venv\Scripts\python -m credit_sql.analytics
.\.venv\Scripts\python -m credit_sql.collections install
.\.venv\Scripts\python -m credit_sql.collections backtest
.\.venv\Scripts\python -m credit_sql.provisioning install
.\.venv\Scripts\python -m credit_sql.provisioning refresh
.\.venv\Scripts\python -m credit_sql.perf
.\.venv\Scripts\python -m credit_sql.reporting install
.\.venv\Scripts\python -m credit_sql.data_dictionary
```

Sau khi đã nạp dữ liệu và tạo mart, chạy lại một lứa có lịch sử tháng trong `config/params.yaml`. Chọn lúc các phiên nạp
và làm mới mart khác đã kết thúc.

```powershell
.\.venv\Scripts\python -m credit_sql.rebuild --vintage 2005
```

Lệnh đối chiếu số dòng và tổng tiền ở bốn bảng lõi của lứa, sau đó so sánh SHA-256 trên toàn bộ dòng của từng mart theo thứ tự
khóa chính. Nếu các chỉ số khác nhau, lệnh ghi hai bản chụp vào JSON và trả mã lỗi.
[Báo cáo tái lập](reports/metrics/reproducibility.json)

## Kết quả

| Hạng mục | Số liệu trên Oracle | Nguồn |
|---|---|---|
| Nạp dữ liệu | 1.325.000 khoản vay và 35.438.657 dòng lịch sử tháng, 0 dòng bị từ chối | [Đối chiếu nạp](reports/metrics/etl_profile.json) |
| Theo dõi danh mục | 282 tháng báo cáo | [Kết quả data mart](reports/metrics/portfolio_marts.json) |
| Nạp lại lứa 2005 | 50.000 khoản vay, 3.880.689 dòng lịch sử tháng và chữ ký của năm mart khớp trước/sau | [Báo cáo tái lập](reports/metrics/reproducibility.json) |
| Điểm thu nợ | AUC 0,9357 kỳ 06/2008 và 0,9799 kỳ 06/2016 | [Backtest](reports/metrics/collections_backtest.json) |
| Tối ưu truy vấn | Truy vấn giải ngân theo lứa tại California giảm từ 22.122 xuống 58 buffer gets | [Benchmark và execution plan](reports/perf/benchmark.json) |

Xem các truy vấn SQL cùng đầu ra tổng hợp trong [danh mục truy vấn](docs/query_catalog.md) và [báo cáo CSV](reports/analytics/).

## Hạn chế

- Phạm vi dữ liệu là vay mua nhà tại Mỹ. Lứa 2017 thiếu vì gói tải về trùng lứa 2016. Lịch sử tháng tập trung vào các lứa
  2003–2012 để vừa dung lượng Oracle Free. Giữ dữ liệu nguồn cục bộ theo điều khoản Freddie Mac. [Hồ sơ dữ liệu](docs/data_profile.md)
- Chính sách thu nợ là mô phỏng. AUC đo khả năng xếp hạng rủi ro trong các kỳ backtest. Dữ liệu nguồn thiếu kết quả của
  từng hành động thu nợ để đo hiệu quả can thiệp. [Chiến lược thu nợ](docs/collections_strategy.md)
- ECL là ước tính giản lược dùng PD 12 tháng, LGD lịch sử và dư nợ tại kỳ báo cáo. Mô hình chỉ bao phủ một phần yêu cầu IFRS 9.
  [Phương pháp dự phòng](docs/provisioning.md)

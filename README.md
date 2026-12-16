# Quản lý danh mục cho vay trên Oracle

Dự án xây dựng cơ sở dữ liệu phân tích danh mục cho vay mua nhà tại Mỹ từ bản mẫu
Freddie Mac Single-Family Loan-Level Dataset. Dữ liệu gồm thông tin khi giải ngân
và lịch sử khoản vay theo tháng, dùng để phân tích quá hạn, chuyển nhóm nợ và tổn thất.
Bản mẫu hiện có thiếu lứa giải ngân 2017. Dữ liệu gốc được lưu cục bộ.

## Thiết lập trên Windows

Cài Oracle AI Database Free và Python 3.10 trở lên. Chuẩn bị dữ liệu mẫu trong
`data/freddie_mac/sample/` và cấp quyền đọc thư mục cho tài khoản dịch vụ Oracle.

```powershell
python -m venv .venv
.\.venv\Scripts\python -m pip install -r requirements.txt
.\.venv\Scripts\python -m pip install -e .
Copy-Item .env.example .env
```

Trong `.env`, đặt `ORACLE_ADMIN_USER=SYS` và điền mật khẩu `SYS` vào
`ORACLE_ADMIN_PASSWORD`. Trình cài đặt kết nối bằng `SYSDBA` để cấp quyền đọc
các view phục vụ execution plan. Điền mật khẩu riêng cho `CREDIT_APP` và đặt
`DATA_DIR_ABS` thành đường dẫn tuyệt đối đến thư mục mẫu. Cấu hình mẫu kết nối
đến PDB `FREEPDB1` qua `localhost:1521` bằng `python-oracledb` thin.

```powershell
.\.venv\Scripts\python -m credit_sql.db setup
.\.venv\Scripts\python -m credit_sql.db ping
```

`setup` chạy hai script trong `sql/00_admin/` để tạo schema, cấp quyền và đăng ký
`FM_SAMPLE_DIR` cho external table. Có thể chạy lại lệnh để khôi phục các quyền
và cập nhật đường dẫn. Dùng mật khẩu hiện tại của `CREDIT_APP` nếu schema đã tồn tại.

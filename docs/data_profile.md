# Hồ sơ dữ liệu Freddie Mac

Nguồn là bản mẫu Freddie Mac Single-Family Loan-Level Dataset về các khoản vay mua nhà ở Mỹ.
`EXT_ORIG` đọc 1,325,000 dòng từ 27 tệp origination.
`EXT_PERF` đọc 35,438,657 dòng từ 10 tệp performance.

Lứa 2017 thiếu trong bản tải về vì gói mẫu 2017 trên máy trùng với gói 2016.

## Số dòng theo lứa giải ngân

Năm lấy từ tên tệp nguồn. Dấu — là lứa nằm ngoài phạm vi đọc của bảng.

| Lứa | Origination | Performance |
| ---: | ---: | ---: |
| 1999 | 50,000 | — |
| 2000 | 50,000 | — |
| 2001 | 50,000 | — |
| 2002 | 50,000 | — |
| 2003 | 50,000 | 4,080,343 |
| 2004 | 50,000 | 3,988,198 |
| 2005 | 50,000 | 3,880,689 |
| 2006 | 50,000 | 3,206,738 |
| 2007 | 50,000 | 3,015,985 |
| 2008 | 50,000 | 2,459,814 |
| 2009 | 50,000 | 3,166,993 |
| 2010 | 50,000 | 3,455,416 |
| 2011 | 50,000 | 3,645,574 |
| 2012 | 50,000 | 4,538,907 |
| 2013 | 50,000 | — |
| 2014 | 50,000 | — |
| 2015 | 50,000 | — |
| 2016 | 50,000 | — |
| 2018 | 50,000 | — |
| 2019 | 50,000 | — |
| 2020 | 50,000 | — |
| 2021 | 50,000 | — |
| 2022 | 50,000 | — |
| 2023 | 50,000 | — |
| 2024 | 50,000 | — |
| 2025 | 50,000 | — |
| 2026 | 25,000 | — |

## Trường trống

Ba cột có nhiều giá trị trống nhất ở mỗi bảng. Tỷ lệ lấy số dòng có giá trị NULL chia cho
tổng số dòng của bảng. Trình đọc bỏ khoảng trắng ở hai đầu trường.

| Bảng | Cột | Số dòng trống | Tỷ lệ |
| --- | --- | ---: | ---: |
| `EXT_ORIG` | `SPECIAL_ELIGIBILITY_PROGRAM` | 1,285,127 | 96.99% |
| `EXT_ORIG` | `PRE_HARP_LOAN_SEQ_NO` | 1,243,331 | 93.84% |
| `EXT_ORIG` | `MSA_METRO_DIVISION` | 282,792 | 21.34% |
| `EXT_PERF` | `DEFECT_SETTLEMENT_DATE` | 35,435,621 | 99.99% |
| `EXT_PERF` | `MI_RECOVERIES` | 35,422,249 | 99.95% |
| `EXT_PERF` | `NET_SALES_PROCEEDS` | 35,422,249 | 99.95% |

## Mã đặc biệt

Các giá trị `9999` và `999` biểu thị dữ liệu không có ở các trường tương ứng.
Trong `DELINQ_CODE`, `RA` là bất động sản do bên cho vay sở hữu (REO), còn `XX` là trạng thái không rõ.
Các mã này được đếm riêng và giữ nguyên trong staging.

| Bảng | Cột | Mã | Số dòng |
| --- | --- | --- | ---: |
| `EXT_ORIG` | `CREDIT_SCORE` | `9999` | 2,128 |
| `EXT_ORIG` | `VANTAGESCORE_4` | `9999` | 1,324,977 |
| `EXT_ORIG` | `MI_PCT` | `999` | 19 |
| `EXT_ORIG` | `ORIG_CLTV` | `999` | 46 |
| `EXT_ORIG` | `ORIG_DTI` | `999` | 93,700 |
| `EXT_ORIG` | `ORIG_LTV` | `999` | 43 |
| `EXT_PERF` | `ELTV` | `999` | 30,090,288 |
| `EXT_PERF` | `DELINQ_CODE` | `RA` | 82,582 |
| `EXT_PERF` | `DELINQ_CODE` | `XX` | 0 |

## Tái lập

Sau khi thiết lập Oracle và chuẩn bị tệp nguồn, chạy `python -m credit_sql.staging`.
Lệnh đọc danh sách lứa performance từ `config/params.yaml` và quét từng tệp trên Oracle.
Kết quả đếm của mọi cột nằm trong [data_profile.json](../reports/metrics/data_profile.json).

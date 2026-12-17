# Từ điển dữ liệu

Danh mục bảng trong schema `CREDIT_APP`, gồm cả bảng tạm dùng khi nạp. Chú thích lấy từ `USER_TAB_COMMENTS` và `USER_COL_COMMENTS`. Cột được trình bày theo thứ tự khai báo. Vị trí khóa chính bắt đầu từ 1.

Tạo lại bằng `python -m credit_sql.data_dictionary`.

## COLLECTION_CAPACITY

Nang luc xu ly theo chien luoc trong moi ky

| Cột | Kiểu Oracle | Cho phép NULL | Vị trí khóa chính | Chú thích |
|---|---|---|---:|---|
| `STRATEGY_CODE` | `VARCHAR2(12 BYTE)` | Không | 1 | Ma chien luoc |
| `CAPACITY` | `NUMBER(8)` | Không | — | So khoan toi da moi ky |

## COLLECTION_MODEL

He so logistic tren thang do goc, theo ky huan luyen

| Cột | Kiểu Oracle | Cho phép NULL | Vị trí khóa chính | Chú thích |
|---|---|---|---:|---|
| `TRAINING_PERIOD` | `DATE` | Không | 1 | Thang moc cua tap huan luyen |
| `INTERCEPT` | `NUMBER` | Không | — | He so chan |
| `DELINQUENCY` | `NUMBER` | Không | — | He so so thang qua han hien tai |
| `PRIOR_DELINQUENCY` | `NUMBER` | Không | — | He so so thang qua han ky lien truoc |
| `RECENT_PEAK` | `NUMBER` | Không | — | He so muc qua han cao nhat cua ba ky |
| `CREDIT_RISK` | `NUMBER` | Không | — | He so diem tin dung quy doi |
| `LEVERAGE` | `NUMBER` | Không | — | He so ty le vay tren gia tri tai san quy doi |
| `AGE_YEARS` | `NUMBER` | Không | — | He so tuoi khoan vay tinh theo nam |
| `MODIFIED` | `NUMBER` | Không | — | He so co tai co cau |
| `MISSING_PRIOR` | `NUMBER` | Không | — | He so co thieu qua han ky truoc |

## COLLECTION_QUEUE

Hang doi thu no theo ky va uu tien

| Cột | Kiểu Oracle | Cho phép NULL | Vị trí khóa chính | Chú thích |
|---|---|---|---:|---|
| `PERIOD` | `DATE` | Không | 1 | Ky cua hang doi |
| `LOAN_ID` | `NUMBER(10)` | Không | 2 | Khoa khoan vay |
| `PRIORITY_RANK` | `NUMBER(8)` | Không | — | Thu tu uu tien toan hang doi |
| `STRATEGY_CODE` | `VARCHAR2(12 BYTE)` | Không | — | Chien luoc duoc gan |
| `EXPECTED_LOSS` | `NUMBER(14,2)` | Không | — | Ton that ky vong mo phong bang USD |
| `STATUS` | `VARCHAR2(12 BYTE)` | Không | — | Trang thai xu ly |

## COLLECTION_QUEUE_AUDIT

Lich su thay doi trang thai xu ly

| Cột | Kiểu Oracle | Cho phép NULL | Vị trí khóa chính | Chú thích |
|---|---|---|---:|---|
| `AUDIT_ID` | `NUMBER` | Không | 1 | Khoa su kien |
| `PERIOD` | `DATE` | Không | — | Ky cua hang doi |
| `LOAN_ID` | `NUMBER(10)` | Không | — | Khoa khoan vay tai thoi diem thay doi |
| `OLD_STATUS` | `VARCHAR2(12 BYTE)` | Không | — | Trang thai truoc khi doi |
| `NEW_STATUS` | `VARCHAR2(12 BYTE)` | Không | — | Trang thai sau khi doi |
| `CHANGED_BY` | `VARCHAR2(128 BYTE)` | Không | — | Tai khoan phien Oracle thuc hien UPDATE |
| `CHANGED_AT` | `TIMESTAMP(6) WITH TIME ZONE` | Không | — | Thoi diem thay doi |

## COLLECTION_RUN_ERROR

Loi khi lam moi hang doi, luu qua rollback

| Cột | Kiểu Oracle | Cho phép NULL | Vị trí khóa chính | Chú thích |
|---|---|---|---:|---|
| `ERROR_ID` | `NUMBER` | Không | 1 | Khoa nhat ky |
| `PERIOD` | `DATE` | Không | — | Ky xu ly gap loi |
| `ERROR_CODE` | `NUMBER` | Không | — | Ma loi Oracle |
| `ERROR_MESSAGE` | `VARCHAR2(1000 BYTE)` | Không | — | Thong diep loi |
| `LOGGED_AT` | `TIMESTAMP(6) WITH TIME ZONE` | Không | — | Thoi diem ghi loi |

## COLLECTION_SCORE

Diem hanh vi va ket qua quan sat sau sau thang

| Cột | Kiểu Oracle | Cho phép NULL | Vị trí khóa chính | Chú thích |
|---|---|---|---:|---|
| `PERIOD` | `DATE` | Không | 1 | Ky cham diem |
| `LOAN_ID` | `NUMBER(10)` | Không | 2 | Khoa khoan vay |
| `PD_6M` | `NUMBER(15,14)` | Không | — | Xac suat cham qua han nghiem trong hoac loss trong sau thang |
| `OUTCOME_D90_6M` | `NUMBER(1)` | Có | — | Co su kien 1, khong thay su kien 0, chua du cua so NULL |
| `TRAINING_PERIOD` | `DATE` | Không | — | Ky cua mo hinh da ap dung |

## DQ_RESULT

Số dòng bị gắn cờ theo lần chạy và quy tắc

| Cột | Kiểu Oracle | Cho phép NULL | Vị trí khóa chính | Chú thích |
|---|---|---|---:|---|
| `RUN_ID` | `NUMBER` | Không | 1 | Mã dùng chung cho mọi quy tắc trong một lần chạy |
| `RULE_ID` | `VARCHAR2(32 BYTE)` | Không | 2 | Mã quy tắc được chạy |
| `RULE_NAME` | `VARCHAR2(120 CHAR)` | Không | — | Tên quy tắc tại thời điểm chạy |
| `SEVERITY` | `VARCHAR2(5 BYTE)` | Không | — | Mức độ của quy tắc tại thời điểm chạy |
| `FAILED_ROWS` | `NUMBER(12)` | Không | — | Số dòng thỏa điều kiện gắn cờ |
| `CHECKED_AT` | `TIMESTAMP(6) WITH TIME ZONE` | Không | — | Thời điểm quy tắc hoàn tất |

## DQ_RULE

Danh mục kiểm tra chất lượng dữ liệu

| Cột | Kiểu Oracle | Cho phép NULL | Vị trí khóa chính | Chú thích |
|---|---|---|---:|---|
| `RULE_ID` | `VARCHAR2(32 BYTE)` | Không | 1 | Mã ổn định của quy tắc |
| `RULE_NAME` | `VARCHAR2(120 CHAR)` | Không | — | Tên mô tả điều kiện kiểm tra |
| `SEVERITY` | `VARCHAR2(5 BYTE)` | Không | — | ERROR cho bất nhất cấu trúc, WARN cho trường hợp cần rà soát |
| `CHECK_SQL` | `VARCHAR2(4000 BYTE)` | Không | — | Câu SELECT đếm dòng bị gắn cờ, nhận một tham số loan_id |

## ECL_LOAN

Dự phòng ECL giản lược theo kỳ, kịch bản và khoản vay

| Cột | Kiểu Oracle | Cho phép NULL | Vị trí khóa chính | Chú thích |
|---|---|---|---:|---|
| `PERIOD` | `DATE` | Không | 1 | Ngày đầu tháng báo cáo |
| `SCENARIO_CODE` | `VARCHAR2(7 BYTE)` | Không | 2 | Kịch bản dùng tính PD 12 tháng |
| `LOAN_ID` | `NUMBER(10)` | Không | 3 | Khóa khoản vay |
| `STAGE` | `NUMBER(1)` | Không | — | Stage xác định theo số tháng quá hạn |
| `PD_12M` | `NUMBER(15,14)` | Không | — | Xác suất chạm vỡ nợ trong 12 tháng |
| `LGD` | `NUMBER(15,14)` | Không | — | Tỷ lệ tổn thất trên dư nợ khi kết thúc theo lứa hoặc danh mục |
| `EAD` | `NUMBER(12,2)` | Không | — | Dư nợ gốc của khoản vay tại kỳ theo USD |
| `ECL` | `NUMBER(14,2)` | Không | — | PD nhân LGD nhân EAD, làm tròn đến cent USD |

## ETL_ORIG_INPUT

Dữ liệu giải ngân của một lứa, riêng theo phiên nạp

| Cột | Kiểu Oracle | Cho phép NULL | Vị trí khóa chính | Chú thích |
|---|---|---|---:|---|
| `CREDIT_SCORE` | `VARCHAR2(32 BYTE)` | Có | — | Trường nguồn CREDIT_SCORE |
| `FIRST_PAYMENT_DATE` | `VARCHAR2(32 BYTE)` | Có | — | Trường nguồn FIRST_PAYMENT_DATE |
| `FIRST_TIME_HOMEBUYER_FLAG` | `VARCHAR2(32 BYTE)` | Có | — | Trường nguồn FIRST_TIME_HOMEBUYER_FLAG |
| `MATURITY_DATE` | `VARCHAR2(32 BYTE)` | Có | — | Trường nguồn MATURITY_DATE |
| `MSA_METRO_DIVISION` | `VARCHAR2(32 BYTE)` | Có | — | Trường nguồn MSA_METRO_DIVISION |
| `MI_PCT` | `VARCHAR2(32 BYTE)` | Có | — | Trường nguồn MI_PCT |
| `NUM_UNITS` | `VARCHAR2(32 BYTE)` | Có | — | Trường nguồn NUM_UNITS |
| `OCCUPANCY_STATUS` | `VARCHAR2(32 BYTE)` | Có | — | Trường nguồn OCCUPANCY_STATUS |
| `ORIG_CLTV` | `VARCHAR2(32 BYTE)` | Có | — | Trường nguồn ORIG_CLTV |
| `ORIG_DTI` | `VARCHAR2(32 BYTE)` | Có | — | Trường nguồn ORIG_DTI |
| `ORIG_UPB` | `VARCHAR2(32 BYTE)` | Có | — | Trường nguồn ORIG_UPB |
| `ORIG_LTV` | `VARCHAR2(32 BYTE)` | Có | — | Trường nguồn ORIG_LTV |
| `ORIG_RATE` | `VARCHAR2(32 BYTE)` | Có | — | Trường nguồn ORIG_RATE |
| `CHANNEL` | `VARCHAR2(32 BYTE)` | Có | — | Trường nguồn CHANNEL |
| `PREPAYMENT_PENALTY_FLAG` | `VARCHAR2(32 BYTE)` | Có | — | Trường nguồn PREPAYMENT_PENALTY_FLAG |
| `AMORTIZATION_TYPE` | `VARCHAR2(32 BYTE)` | Có | — | Trường nguồn AMORTIZATION_TYPE |
| `PROPERTY_STATE` | `VARCHAR2(32 BYTE)` | Có | — | Trường nguồn PROPERTY_STATE |
| `PROPERTY_TYPE` | `VARCHAR2(32 BYTE)` | Có | — | Trường nguồn PROPERTY_TYPE |
| `POSTAL_CODE` | `VARCHAR2(32 BYTE)` | Có | — | Trường nguồn POSTAL_CODE |
| `LOAN_SEQ_NO` | `VARCHAR2(32 BYTE)` | Có | — | Trường nguồn LOAN_SEQ_NO |
| `LOAN_PURPOSE` | `VARCHAR2(32 BYTE)` | Có | — | Trường nguồn LOAN_PURPOSE |
| `ORIG_TERM` | `VARCHAR2(32 BYTE)` | Có | — | Trường nguồn ORIG_TERM |
| `NUM_BORROWERS` | `VARCHAR2(32 BYTE)` | Có | — | Trường nguồn NUM_BORROWERS |
| `SELLER_NAME` | `VARCHAR2(128 BYTE)` | Có | — | Trường nguồn SELLER_NAME |
| `SUPER_CONFORMING_FLAG` | `VARCHAR2(32 BYTE)` | Có | — | Trường nguồn SUPER_CONFORMING_FLAG |
| `PRE_HARP_LOAN_SEQ_NO` | `VARCHAR2(32 BYTE)` | Có | — | Trường nguồn PRE_HARP_LOAN_SEQ_NO |
| `SPECIAL_ELIGIBILITY_PROGRAM` | `VARCHAR2(32 BYTE)` | Có | — | Trường nguồn SPECIAL_ELIGIBILITY_PROGRAM |
| `HARP_INDICATOR` | `VARCHAR2(32 BYTE)` | Có | — | Trường nguồn HARP_INDICATOR |
| `PROPERTY_VALUATION_METHOD` | `VARCHAR2(32 BYTE)` | Có | — | Trường nguồn PROPERTY_VALUATION_METHOD |
| `INTEREST_ONLY_INDICATOR` | `VARCHAR2(32 BYTE)` | Có | — | Trường nguồn INTEREST_ONLY_INDICATOR |
| `VANTAGESCORE_4` | `VARCHAR2(32 BYTE)` | Có | — | Trường nguồn VANTAGESCORE_4 |
| `SOURCE_ROW` | `NUMBER` | Không | 1 | Thứ tự dòng khi đọc tệp |

## ETL_PERF_INPUT

Dữ liệu lịch sử của một lứa, riêng theo phiên nạp

| Cột | Kiểu Oracle | Cho phép NULL | Vị trí khóa chính | Chú thích |
|---|---|---|---:|---|
| `LOAN_SEQ_NO` | `VARCHAR2(32 BYTE)` | Có | — | Trường nguồn LOAN_SEQ_NO |
| `REPORTING_PERIOD` | `VARCHAR2(32 BYTE)` | Có | — | Trường nguồn REPORTING_PERIOD |
| `CURRENT_UPB` | `VARCHAR2(32 BYTE)` | Có | — | Trường nguồn CURRENT_UPB |
| `DELINQ_CODE` | `VARCHAR2(32 BYTE)` | Có | — | Trường nguồn DELINQ_CODE |
| `LOAN_AGE` | `VARCHAR2(32 BYTE)` | Có | — | Trường nguồn LOAN_AGE |
| `REMAINING_MONTHS` | `VARCHAR2(32 BYTE)` | Có | — | Trường nguồn REMAINING_MONTHS |
| `DEFECT_SETTLEMENT_DATE` | `VARCHAR2(32 BYTE)` | Có | — | Trường nguồn DEFECT_SETTLEMENT_DATE |
| `MOD_FLAG` | `VARCHAR2(32 BYTE)` | Có | — | Trường nguồn MOD_FLAG |
| `ZERO_BALANCE_CODE` | `VARCHAR2(32 BYTE)` | Có | — | Trường nguồn ZERO_BALANCE_CODE |
| `ZERO_BALANCE_DATE` | `VARCHAR2(32 BYTE)` | Có | — | Trường nguồn ZERO_BALANCE_DATE |
| `CURRENT_RATE` | `VARCHAR2(32 BYTE)` | Có | — | Trường nguồn CURRENT_RATE |
| `NON_INTEREST_BEARING_UPB` | `VARCHAR2(32 BYTE)` | Có | — | Trường nguồn NON_INTEREST_BEARING_UPB |
| `LAST_PAID_INSTALLMENT_DATE` | `VARCHAR2(32 BYTE)` | Có | — | Trường nguồn LAST_PAID_INSTALLMENT_DATE |
| `MI_RECOVERIES` | `VARCHAR2(32 BYTE)` | Có | — | Trường nguồn MI_RECOVERIES |
| `NET_SALES_PROCEEDS` | `VARCHAR2(32 BYTE)` | Có | — | Trường nguồn NET_SALES_PROCEEDS |
| `NON_MI_RECOVERIES` | `VARCHAR2(32 BYTE)` | Có | — | Trường nguồn NON_MI_RECOVERIES |
| `TOTAL_EXPENSES` | `VARCHAR2(32 BYTE)` | Có | — | Trường nguồn TOTAL_EXPENSES |
| `LEGAL_COSTS` | `VARCHAR2(32 BYTE)` | Có | — | Trường nguồn LEGAL_COSTS |
| `MAINTENANCE_PRESERVATION_COSTS` | `VARCHAR2(32 BYTE)` | Có | — | Trường nguồn MAINTENANCE_PRESERVATION_COSTS |
| `TAXES_AND_INSURANCE` | `VARCHAR2(32 BYTE)` | Có | — | Trường nguồn TAXES_AND_INSURANCE |
| `MISC_EXPENSES` | `VARCHAR2(32 BYTE)` | Có | — | Trường nguồn MISC_EXPENSES |
| `ACTUAL_LOSS` | `VARCHAR2(32 BYTE)` | Có | — | Trường nguồn ACTUAL_LOSS |
| `CUM_MOD_COSTS` | `VARCHAR2(32 BYTE)` | Có | — | Trường nguồn CUM_MOD_COSTS |
| `INTEREST_RATE_STEP_INDICATOR` | `VARCHAR2(32 BYTE)` | Có | — | Trường nguồn INTEREST_RATE_STEP_INDICATOR |
| `PAYMENT_DEFERRAL_FLAG` | `VARCHAR2(32 BYTE)` | Có | — | Trường nguồn PAYMENT_DEFERRAL_FLAG |
| `ELTV` | `VARCHAR2(32 BYTE)` | Có | — | Trường nguồn ELTV |
| `REMOVAL_UPB` | `VARCHAR2(32 BYTE)` | Có | — | Trường nguồn REMOVAL_UPB |
| `DELINQUENT_ACCRUED_INTEREST` | `VARCHAR2(32 BYTE)` | Có | — | Trường nguồn DELINQUENT_ACCRUED_INTEREST |
| `DELINQUENCY_DUE_TO_DISASTER` | `VARCHAR2(32 BYTE)` | Có | — | Trường nguồn DELINQUENCY_DUE_TO_DISASTER |
| `BORROWER_ASSISTANCE_PLAN` | `VARCHAR2(32 BYTE)` | Có | — | Trường nguồn BORROWER_ASSISTANCE_PLAN |
| `CURRENT_PERIOD_MOD_COSTS` | `VARCHAR2(32 BYTE)` | Có | — | Trường nguồn CURRENT_PERIOD_MOD_COSTS |
| `INTEREST_BEARING_UPB` | `VARCHAR2(32 BYTE)` | Có | — | Trường nguồn INTEREST_BEARING_UPB |
| `MI_CANCELLATION_INDICATOR` | `VARCHAR2(32 BYTE)` | Có | — | Trường nguồn MI_CANCELLATION_INDICATOR |
| `SERVICER_NAME` | `VARCHAR2(128 BYTE)` | Có | — | Trường nguồn SERVICER_NAME |
| `BANKRUPTCY_CRAMDOWN_COSTS` | `VARCHAR2(32 BYTE)` | Có | — | Trường nguồn BANKRUPTCY_CRAMDOWN_COSTS |
| `SOURCE_ROW` | `NUMBER` | Không | 1 | Thứ tự dòng khi đọc tệp |

## ETL_RUN_LOG

Kết quả từng lần nạp và thu thập thống kê

| Cột | Kiểu Oracle | Cho phép NULL | Vị trí khóa chính | Chú thích |
|---|---|---|---:|---|
| `RUN_ID` | `NUMBER` | Không | 1 | Định danh lần ghi nhật ký |
| `STEP` | `VARCHAR2(20 BYTE)` | Không | — | Bước nạp hoặc thu thập thống kê |
| `VINTAGE` | `NUMBER(4)` | Có | — | Lứa theo năm trên tên tệp nguồn |
| `STATUS` | `VARCHAR2(7 BYTE)` | Không | — | Kết quả sau khi kết thúc giao dịch |
| `ROWS_PROCESSED` | `NUMBER` | Có | — | Số dòng đích ghi thành công |
| `STARTED_AT` | `TIMESTAMP(6) WITH TIME ZONE` | Không | — | Thời điểm bắt đầu |
| `ENDED_AT` | `TIMESTAMP(6) WITH TIME ZONE` | Không | — | Thời điểm kết thúc |
| `MESSAGE` | `VARCHAR2(2000 CHAR)` | Có | — | Số dòng đối chiếu hoặc thông tin lỗi |

## LOAN

Thông tin tại thời điểm giải ngân, mỗi dòng một khoản vay

| Cột | Kiểu Oracle | Cho phép NULL | Vị trí khóa chính | Chú thích |
|---|---|---|---:|---|
| `LOAN_ID` | `NUMBER(10)` | Không | 1 | Khóa nội bộ tự sinh của khoản vay |
| `LOAN_SEQ_NO` | `VARCHAR2(12 BYTE)` | Không | — | Mã khoản vay Freddie Mac |
| `VINTAGE_YEAR` | `NUMBER(4)` | Không | — | Năm giải ngân theo lứa của tệp nguồn |
| `CREDIT_SCORE` | `NUMBER(3)` | Có | — | Điểm tín dụng tại giải ngân, NULL khi không có |
| `FIRST_PAYMENT_DATE` | `DATE` | Có | — | Tháng thanh toán đầu tiên |
| `FIRST_TIME_HOMEBUYER_FLAG` | `CHAR(1 BYTE)` | Có | — | Mã mua nhà lần đầu |
| `MATURITY_DATE` | `DATE` | Có | — | Tháng đáo hạn ban đầu |
| `MSA_METRO_DIVISION` | `CHAR(5 BYTE)` | Có | — | Mã vùng thống kê hoặc phân vùng đô thị của tài sản |
| `MI_PCT` | `NUMBER(3)` | Có | — | Tỷ lệ bảo hiểm thế chấp, đơn vị phần trăm |
| `NUM_UNITS` | `NUMBER(1)` | Có | — | Số đơn vị nhà ở dùng làm tài sản bảo đảm |
| `OCCUPANCY_STATUS` | `CHAR(1 BYTE)` | Có | — | Mã mục đích sử dụng nhà |
| `ORIG_CLTV` | `NUMBER(3)` | Có | — | Tỷ lệ tổng dư nợ có bảo đảm trên giá trị tài sản lúc giải ngân, đơn vị phần trăm |
| `ORIG_DTI` | `NUMBER(3)` | Có | — | Tỷ lệ nghĩa vụ nợ trên thu nhập lúc giải ngân, đơn vị phần trăm |
| `ORIG_UPB` | `NUMBER(12,2)` | Không | — | Dư nợ gốc tại giải ngân theo công bố, USD |
| `ORIG_LTV` | `NUMBER(3)` | Có | — | Tỷ lệ dư nợ khoản vay trên giá trị tài sản lúc giải ngân, đơn vị phần trăm |
| `ORIG_RATE` | `NUMBER(8,5)` | Có | — | Lãi suất tại giải ngân, đơn vị phần trăm |
| `CHANNEL` | `CHAR(1 BYTE)` | Có | — | Mã kênh giải ngân |
| `PREPAYMENT_PENALTY_FLAG` | `CHAR(1 BYTE)` | Có | — | Cờ có phạt trả trước hạn |
| `AMORTIZATION_TYPE` | `CHAR(3 BYTE)` | Có | — | Mã loại lãi suất dùng để khấu hao khoản vay |
| `PROPERTY_STATE` | `CHAR(2 BYTE)` | Có | — | Mã bang hoặc vùng lãnh thổ của tài sản bảo đảm |
| `PROPERTY_TYPE` | `CHAR(2 BYTE)` | Có | — | Mã loại tài sản bảo đảm |
| `POSTAL_CODE` | `CHAR(3 BYTE)` | Có | — | Ba chữ số đầu mã bưu chính được công bố |
| `LOAN_PURPOSE` | `CHAR(1 BYTE)` | Có | — | Mã mục đích khoản vay |
| `ORIG_TERM` | `NUMBER(3)` | Có | — | Kỳ hạn theo hợp đồng tại giải ngân, tính theo tháng |
| `NUM_BORROWERS` | `NUMBER(2)` | Có | — | Số người vay của khoản vay |
| `SELLER_ID` | `NUMBER(8)` | Có | — | Khóa nội bộ của bên bán khoản vay |
| `SUPER_CONFORMING_FLAG` | `CHAR(1 BYTE)` | Có | — | Cờ khoản vay thuộc diện Super Conforming |
| `PRE_HARP_LOAN_SEQ_NO` | `VARCHAR2(12 BYTE)` | Có | — | Mã nguồn của khoản vay trước tái cấp vốn HARP |
| `SPECIAL_ELIGIBILITY_PROGRAM` | `CHAR(1 BYTE)` | Có | — | Mã chương trình đủ điều kiện đặc biệt |
| `HARP_INDICATOR` | `CHAR(1 BYTE)` | Có | — | Cờ tái cấp vốn HARP |
| `PROPERTY_VALUATION_METHOD` | `CHAR(1 BYTE)` | Có | — | Mã phương pháp định giá tài sản |
| `INTEREST_ONLY_INDICATOR` | `CHAR(1 BYTE)` | Có | — | Cờ có giai đoạn chỉ trả lãi |
| `VANTAGESCORE_4` | `NUMBER(3)` | Có | — | Điểm VantageScore 4.0 tại giải ngân, NULL khi không có |

## LOAN_LOSS

Số liệu tổn thất và các cấu phần của khoản vay đủ điều kiện công bố

| Cột | Kiểu Oracle | Cho phép NULL | Vị trí khóa chính | Chú thích |
|---|---|---|---:|---|
| `LOAN_ID` | `NUMBER(10)` | Không | 1 | Khóa khoản vay có số liệu tổn thất |
| `MI_RECOVERIES` | `NUMBER(14,2)` | Có | — | Khoản thu hồi từ bảo hiểm thế chấp theo dấu nguồn, USD |
| `NET_SALES_PROCEEDS` | `NUMBER(14,2)` | Có | — | Số tiền thu ròng khi bán tài sản theo dấu nguồn, USD |
| `NON_MI_RECOVERIES` | `NUMBER(14,2)` | Có | — | Khoản thu hồi ngoài bảo hiểm thế chấp theo dấu nguồn, USD |
| `TOTAL_EXPENSES` | `NUMBER(14,2)` | Có | — | Tổng chi phí xử lý do nguồn công bố, USD |
| `LEGAL_COSTS` | `NUMBER(14,2)` | Có | — | Chi phí pháp lý theo dấu nguồn, USD |
| `MAINTENANCE_PRESERVATION_COSTS` | `NUMBER(14,2)` | Có | — | Chi phí bảo trì và bảo quản tài sản theo dấu nguồn, USD |
| `TAXES_AND_INSURANCE` | `NUMBER(14,2)` | Có | — | Thuế và bảo hiểm liên quan tới xử lý tài sản, USD |
| `MISC_EXPENSES` | `NUMBER(14,2)` | Có | — | Các chi phí xử lý khác theo dấu nguồn, USD |
| `DELINQUENT_ACCRUED_INTEREST` | `NUMBER(14,2)` | Có | — | Lãi quá hạn đã tích lũy theo công bố, USD |
| `ACTUAL_LOSS` | `NUMBER(14,2)` | Có | — | Tổn thất thực tế do Freddie Mac công bố, số âm là khoản lãi, USD |

## LOAN_MONTH

Lịch sử khoản vay tại từng tháng báo cáo

| Cột | Kiểu Oracle | Cho phép NULL | Vị trí khóa chính | Chú thích |
|---|---|---|---:|---|
| `LOAN_ID` | `NUMBER(10)` | Không | 1 | Khóa khoản vay được theo dõi |
| `PERIOD` | `DATE` | Không | 2 | Ngày đầu tháng báo cáo |
| `CURRENT_UPB` | `NUMBER(12,2)` | Không | — | Dư nợ gốc hiện hành theo công bố, USD |
| `DELINQ_CODE` | `VARCHAR2(2 BYTE)` | Không | — | Mã quá hạn gốc của Freddie Mac |
| `DELINQ_MONTHS` | `NUMBER(2)` | Có | — | Số tháng quá hạn suy ra từ mã số, NULL với RA hoặc XX |
| `LOAN_AGE` | `NUMBER(4)` | Có | — | Tuổi khoản vay theo tháng, có thể tính lại khi điều chỉnh |
| `REMAINING_MONTHS` | `NUMBER(4)` | Có | — | Số tháng còn lại tới khi đáo hạn theo hợp đồng hiện hành |
| `DEFECT_SETTLEMENT_DATE` | `DATE` | Có | — | Tháng xác nhận lỗi thẩm định hoặc quản lý khoản vay |
| `MOD_FLAG` | `CHAR(1 BYTE)` | Có | — | Mã điều chỉnh trong kỳ hoặc kỳ trước |
| `CURRENT_RATE` | `NUMBER(8,5)` | Có | — | Lãi suất hiện hành, đơn vị phần trăm |
| `NON_INTEREST_BEARING_UPB` | `NUMBER(12,2)` | Có | — | Phần dư nợ gốc không tính lãi theo công bố, USD |
| `LAST_PAID_INSTALLMENT_DATE` | `DATE` | Có | — | Tháng đến hạn của kỳ thanh toán gần nhất đã được trả |
| `CUM_MOD_COSTS` | `NUMBER(14,2)` | Có | — | Chi phí điều chỉnh lũy kế do nguồn công bố, USD |
| `INTEREST_RATE_STEP_INDICATOR` | `CHAR(1 BYTE)` | Có | — | Cờ lãi suất bậc thang sau điều chỉnh |
| `PAYMENT_DEFERRAL_FLAG` | `CHAR(1 BYTE)` | Có | — | Mã hoãn thanh toán trong kỳ hoặc kỳ trước |
| `ELTV` | `NUMBER(3)` | Có | — | Tỷ lệ dư nợ trên giá trị tài sản ước tính, đơn vị phần trăm |
| `DELINQUENCY_DUE_TO_DISASTER` | `CHAR(1 BYTE)` | Có | — | Cờ quá hạn do thiên tai |
| `BORROWER_ASSISTANCE_PLAN` | `CHAR(1 BYTE)` | Có | — | Mã chương trình hỗ trợ người vay |
| `CURRENT_PERIOD_MOD_COSTS` | `NUMBER(14,2)` | Có | — | Chi phí điều chỉnh trong kỳ do nguồn công bố, USD |
| `INTEREST_BEARING_UPB` | `NUMBER(12,2)` | Có | — | Phần dư nợ gốc có tính lãi theo công bố, USD |
| `MI_CANCELLATION_INDICATOR` | `CHAR(1 BYTE)` | Có | — | Cờ hủy bảo hiểm thế chấp |
| `SERVICER_ID` | `NUMBER(8)` | Có | — | Khóa nội bộ đơn vị quản lý khoản vay tại kỳ báo cáo |
| `BANKRUPTCY_CRAMDOWN_COSTS` | `NUMBER(14,2)` | Có | — | Chi phí giảm nghĩa vụ nợ theo phán quyết phá sản được báo cáo trong kỳ, USD |

## LOAN_TERMINATION

Sự kiện về dư nợ không của khoản vay

| Cột | Kiểu Oracle | Cho phép NULL | Vị trí khóa chính | Chú thích |
|---|---|---|---:|---|
| `LOAN_ID` | `NUMBER(10)` | Không | 1 | Khoản vay có sự kiện về dư nợ không |
| `ZERO_BALANCE_CODE` | `CHAR(2 BYTE)` | Không | — | Mã gốc chỉ lý do dư nợ về không |
| `ZERO_BALANCE_DATE` | `DATE` | Không | — | Ngày đầu tháng có hiệu lực của sự kiện |
| `REMOVAL_UPB` | `NUMBER(12,2)` | Có | — | Dư nợ gốc ngay trước sự kiện dư nợ về không, USD |
| `LOSS_ELIGIBLE_LOAN_ID` | `NUMBER(10)` | Có | — | Khóa tham chiếu tổn thất, có giá trị khi mã kết thúc là 02, 03, 09 hoặc 15 |

## MART_LOSS_SEVERITY

Tổn thất ròng trên dư nợ khi kết thúc theo danh mục, bang hoặc lứa

| Cột | Kiểu Oracle | Cho phép NULL | Vị trí khóa chính | Chú thích |
|---|---|---|---:|---|
| `SEGMENT_TYPE` | `VARCHAR2(10 BYTE)` | Không | 1 | Chiều phân khúc PORTFOLIO, STATE hoặc VINTAGE |
| `SEGMENT_VALUE` | `VARCHAR2(10 BYTE)` | Không | 2 | ALL, mã bang hoặc năm giải ngân theo chiều phân khúc |
| `LOANS` | `NUMBER(10)` | Không | — | Số khoản có tổn thất công bố và dư nợ khi kết thúc dương |
| `NET_LOSS` | `NUMBER(18,2)` | Không | — | Tổng tổn thất ròng theo USD, giữ nguyên dấu nguồn |
| `REMOVAL_UPB` | `NUMBER(18,2)` | Không | — | Tổng dư nợ khi kết thúc của cùng tập khoản theo USD |
| `SEVERITY` | `NUMBER` | Không | — | Tổng tổn thất ròng chia tổng dư nợ khi kết thúc |

## MART_PORTFOLIO_MONTH

Số khoản và dư nợ theo tháng báo cáo và nhóm trạng thái

| Cột | Kiểu Oracle | Cho phép NULL | Vị trí khóa chính | Chú thích |
|---|---|---|---:|---|
| `PERIOD` | `DATE` | Không | 1 | Ngày đầu tháng báo cáo |
| `BUCKET` | `VARCHAR2(5 BYTE)` | Không | 2 | Nhóm trạng thái của khoản vay trong tháng |
| `LOAN_COUNT` | `NUMBER(10)` | Không | — | Số khoản có dòng lịch sử trong tháng |
| `UPB` | `NUMBER(18,2)` | Không | — | Tổng dư nợ gốc thực tế theo USD |

## MART_ROLL_RATE

Số khoản và tỷ lệ chuyển nhóm trạng thái sang tháng lịch kế tiếp

| Cột | Kiểu Oracle | Cho phép NULL | Vị trí khóa chính | Chú thích |
|---|---|---|---:|---|
| `PERIOD` | `DATE` | Không | 1 | Ngày đầu tháng xuất phát |
| `FROM_BUCKET` | `VARCHAR2(5 BYTE)` | Không | 2 | Nhóm trạng thái đang hoạt động ở tháng xuất phát |
| `TO_BUCKET` | `VARCHAR2(5 BYTE)` | Không | 3 | Nhóm ở tháng lịch kế tiếp, OTHER nếu thiếu dòng |
| `LOAN_COUNT` | `NUMBER(10)` | Không | — | Số khoản của cặp nhóm xuất phát và đích |
| `RATE` | `NUMBER` | Không | — | Tỷ lệ trên tổng số khoản cùng tháng và nhóm xuất phát |

## MART_VINTAGE

Tỷ lệ từng quan sát quá hạn từ 90 ngày theo lứa giải ngân và tuổi khoản vay

| Cột | Kiểu Oracle | Cho phép NULL | Vị trí khóa chính | Chú thích |
|---|---|---|---:|---|
| `VINTAGE_YEAR` | `NUMBER(4)` | Không | 1 | Năm giải ngân |
| `LOAN_AGE` | `NUMBER(4)` | Không | 2 | Tuổi khoản vay tính bằng tháng |
| `LOANS` | `NUMBER(10)` | Không | — | Số khoản trong lứa có ít nhất một dòng tuổi hợp lệ |
| `CUM_EVER_D90` | `NUMBER(10)` | Không | — | Số khoản từng được ghi nhận ở D90 hoặc D120P đến tuổi đang xét |
| `CUM_RATE` | `NUMBER` | Không | — | Tỷ lệ lũy kế trên mẫu số cố định của lứa |

## MART_WORKOUT

Kết quả 12 tháng theo hình thức điều chỉnh hoặc hoãn thanh toán đầu tiên

| Cột | Kiểu Oracle | Cho phép NULL | Vị trí khóa chính | Chú thích |
|---|---|---|---:|---|
| `TREATMENT` | `VARCHAR2(12 BYTE)` | Không | 1 | MODIFICATION, DEFERRAL hoặc BOTH nếu hai hình thức cùng kỳ |
| `LOANS` | `NUMBER(10)` | Không | — | Số khoản xác định được kết quả trong cửa sổ 12 tháng |
| `TREATED_LOANS` | `NUMBER(10)` | Không | — | Số khoản có hình thức xử lý lần đầu quan sát được |
| `REDEFAULTED_LOANS` | `NUMBER(10)` | Không | — | Số khoản chạm D90, D120P hoặc kết thúc tổn thất trong cửa sổ |
| `REDEFAULT_12M` | `NUMBER` | Có | — | Tỷ lệ tái quá hạn trên số khoản xác định được kết quả |

## REF_AMORTIZATION_TYPE

Loại lãi suất của khoản vay

| Cột | Kiểu Oracle | Cho phép NULL | Vị trí khóa chính | Chú thích |
|---|---|---|---:|---|
| `AMORTIZATION_CODE` | `CHAR(3 BYTE)` | Không | 1 | Mã gốc từ Freddie Mac dùng cho loại lãi suất của khoản vay |
| `DESCRIPTION` | `VARCHAR2(160 CHAR)` | Không | — | Diễn giải mã |

## REF_BORROWER_ASSISTANCE

Chương trình hỗ trợ người vay

| Cột | Kiểu Oracle | Cho phép NULL | Vị trí khóa chính | Chú thích |
|---|---|---|---:|---|
| `ASSISTANCE_CODE` | `CHAR(1 BYTE)` | Không | 1 | Mã gốc từ Freddie Mac dùng cho chương trình hỗ trợ người vay |
| `DESCRIPTION` | `VARCHAR2(160 CHAR)` | Không | — | Diễn giải mã |

## REF_CHANNEL

Kênh giải ngân

| Cột | Kiểu Oracle | Cho phép NULL | Vị trí khóa chính | Chú thích |
|---|---|---|---:|---|
| `CHANNEL_CODE` | `CHAR(1 BYTE)` | Không | 1 | Mã gốc từ Freddie Mac dùng cho kênh giải ngân |
| `DESCRIPTION` | `VARCHAR2(160 CHAR)` | Không | — | Diễn giải mã |

## REF_COLLECTION_STRATEGY

Danh muc chien luoc thu no mo phong

| Cột | Kiểu Oracle | Cho phép NULL | Vị trí khóa chính | Chú thích |
|---|---|---|---:|---|
| `STRATEGY_CODE` | `VARCHAR2(12 BYTE)` | Không | 1 | Ma chien luoc |
| `DESCRIPTION` | `VARCHAR2(150 BYTE)` | Không | — | Mo ta chien luoc |

## REF_DELINQUENCY

Trạng thái quá hạn được công bố theo tháng

| Cột | Kiểu Oracle | Cho phép NULL | Vị trí khóa chính | Chú thích |
|---|---|---|---:|---|
| `DELINQ_CODE` | `VARCHAR2(2 BYTE)` | Không | 1 | Mã gốc từ Freddie Mac dùng cho trạng thái quá hạn được công bố theo tháng |
| `DESCRIPTION` | `VARCHAR2(160 CHAR)` | Không | — | Diễn giải mã |

## REF_DELINQ_BUCKET

Nhóm trạng thái sử dụng khi phân tích danh mục

| Cột | Kiểu Oracle | Cho phép NULL | Vị trí khóa chính | Chú thích |
|---|---|---|---:|---|
| `BUCKET_CODE` | `VARCHAR2(5 BYTE)` | Không | 1 | Mã nhóm trạng thái dùng trong phân tích |
| `DESCRIPTION` | `VARCHAR2(160 CHAR)` | Không | — | Diễn giải mã |

## REF_FIRST_TIME_HOMEBUYER

Tình trạng mua nhà lần đầu

| Cột | Kiểu Oracle | Cho phép NULL | Vị trí khóa chính | Chú thích |
|---|---|---|---:|---|
| `HOMEBUYER_CODE` | `CHAR(1 BYTE)` | Không | 1 | Mã gốc từ Freddie Mac dùng cho tình trạng mua nhà lần đầu |
| `DESCRIPTION` | `VARCHAR2(160 CHAR)` | Không | — | Diễn giải mã |

## REF_LOAN_PURPOSE

Mục đích cấp vốn

| Cột | Kiểu Oracle | Cho phép NULL | Vị trí khóa chính | Chú thích |
|---|---|---|---:|---|
| `PURPOSE_CODE` | `CHAR(1 BYTE)` | Không | 1 | Mã gốc từ Freddie Mac dùng cho mục đích cấp vốn |
| `DESCRIPTION` | `VARCHAR2(160 CHAR)` | Không | — | Diễn giải mã |

## REF_MI_CANCELLATION

Trạng thái hủy bảo hiểm thế chấp

| Cột | Kiểu Oracle | Cho phép NULL | Vị trí khóa chính | Chú thích |
|---|---|---|---:|---|
| `MI_CANCELLATION_CODE` | `CHAR(1 BYTE)` | Không | 1 | Mã gốc từ Freddie Mac dùng cho trạng thái hủy bảo hiểm thế chấp |
| `DESCRIPTION` | `VARCHAR2(160 CHAR)` | Không | — | Diễn giải mã |

## REF_MODIFICATION

Trạng thái điều chỉnh khoản vay

| Cột | Kiểu Oracle | Cho phép NULL | Vị trí khóa chính | Chú thích |
|---|---|---|---:|---|
| `MOD_FLAG` | `CHAR(1 BYTE)` | Không | 1 | Mã gốc từ Freddie Mac dùng cho trạng thái điều chỉnh khoản vay |
| `DESCRIPTION` | `VARCHAR2(160 CHAR)` | Không | — | Diễn giải mã |

## REF_MSA_METRO_DIVISION

Vùng thống kê đô thị hoặc phân vùng đô thị của tài sản

| Cột | Kiểu Oracle | Cho phép NULL | Vị trí khóa chính | Chú thích |
|---|---|---|---:|---|
| `MSA_CODE` | `CHAR(5 BYTE)` | Không | 1 | Mã gốc từ Freddie Mac dùng cho vùng thống kê đô thị hoặc phân vùng đô thị của tài sản |

## REF_OCCUPANCY

Mục đích sử dụng nhà thế chấp

| Cột | Kiểu Oracle | Cho phép NULL | Vị trí khóa chính | Chú thích |
|---|---|---|---:|---|
| `OCCUPANCY_CODE` | `CHAR(1 BYTE)` | Không | 1 | Mã gốc từ Freddie Mac dùng cho mục đích sử dụng nhà thế chấp |
| `DESCRIPTION` | `VARCHAR2(160 CHAR)` | Không | — | Diễn giải mã |

## REF_PAYMENT_DEFERRAL

Trạng thái hoãn thanh toán

| Cột | Kiểu Oracle | Cho phép NULL | Vị trí khóa chính | Chú thích |
|---|---|---|---:|---|
| `DEFERRAL_CODE` | `CHAR(1 BYTE)` | Không | 1 | Mã gốc từ Freddie Mac dùng cho trạng thái hoãn thanh toán |
| `DESCRIPTION` | `VARCHAR2(160 CHAR)` | Không | — | Diễn giải mã |

## REF_POSTAL_CODE

Tiền tố mã bưu chính của tài sản

| Cột | Kiểu Oracle | Cho phép NULL | Vị trí khóa chính | Chú thích |
|---|---|---|---:|---|
| `POSTAL_CODE` | `CHAR(3 BYTE)` | Không | 1 | Mã gốc từ Freddie Mac dùng cho tiền tố mã bưu chính của tài sản |

## REF_PROPERTY_TYPE

Loại tài sản bảo đảm

| Cột | Kiểu Oracle | Cho phép NULL | Vị trí khóa chính | Chú thích |
|---|---|---|---:|---|
| `PROPERTY_TYPE_CODE` | `CHAR(2 BYTE)` | Không | 1 | Mã gốc từ Freddie Mac dùng cho loại tài sản bảo đảm |
| `DESCRIPTION` | `VARCHAR2(160 CHAR)` | Không | — | Diễn giải mã |

## REF_SELLER

Tên bên bán khoản vay cho Freddie Mac

| Cột | Kiểu Oracle | Cho phép NULL | Vị trí khóa chính | Chú thích |
|---|---|---|---:|---|
| `SELLER_ID` | `NUMBER(8)` | Không | 1 | Khóa nội bộ tự sinh của tên tổ chức được công bố |
| `SELLER_NAME` | `VARCHAR2(128 BYTE)` | Không | — | Tên duy nhất như được Freddie Mac công bố |

## REF_SERVICER

Tên đơn vị quản lý khoản vay theo tháng

| Cột | Kiểu Oracle | Cho phép NULL | Vị trí khóa chính | Chú thích |
|---|---|---|---:|---|
| `SERVICER_ID` | `NUMBER(8)` | Không | 1 | Khóa nội bộ tự sinh của tên tổ chức được công bố |
| `SERVICER_NAME` | `VARCHAR2(128 BYTE)` | Không | — | Tên duy nhất như được Freddie Mac công bố |

## REF_SPECIAL_ELIGIBILITY

Chương trình đủ điều kiện đặc biệt

| Cột | Kiểu Oracle | Cho phép NULL | Vị trí khóa chính | Chú thích |
|---|---|---|---:|---|
| `PROGRAM_CODE` | `CHAR(1 BYTE)` | Không | 1 | Mã gốc từ Freddie Mac dùng cho chương trình đủ điều kiện đặc biệt |
| `DESCRIPTION` | `VARCHAR2(160 CHAR)` | Không | — | Diễn giải mã |

## REF_STATE

Bang hoặc vùng lãnh thổ của tài sản bảo đảm

| Cột | Kiểu Oracle | Cho phép NULL | Vị trí khóa chính | Chú thích |
|---|---|---|---:|---|
| `STATE_CODE` | `CHAR(2 BYTE)` | Không | 1 | Mã gốc từ Freddie Mac dùng cho bang hoặc vùng lãnh thổ của tài sản bảo đảm |

## REF_VALUATION_METHOD

Phương pháp định giá tài sản bảo đảm

| Cột | Kiểu Oracle | Cho phép NULL | Vị trí khóa chính | Chú thích |
|---|---|---|---:|---|
| `METHOD_CODE` | `CHAR(1 BYTE)` | Không | 1 | Mã gốc từ Freddie Mac dùng cho phương pháp định giá tài sản bảo đảm |
| `DESCRIPTION` | `VARCHAR2(160 CHAR)` | Không | — | Diễn giải mã |

## REF_YES_NO

Mã có hoặc không dùng chung cho các cờ nhị phân

| Cột | Kiểu Oracle | Cho phép NULL | Vị trí khóa chính | Chú thích |
|---|---|---|---:|---|
| `FLAG_CODE` | `CHAR(1 BYTE)` | Không | 1 | Mã gốc từ Freddie Mac dùng cho mã có hoặc không dùng chung cho các cờ nhị phân |
| `DESCRIPTION` | `VARCHAR2(160 CHAR)` | Không | — | Diễn giải mã |

## REF_ZERO_BALANCE

Lý do dư nợ về không hoặc khoản vay rời danh mục

| Cột | Kiểu Oracle | Cho phép NULL | Vị trí khóa chính | Chú thích |
|---|---|---|---:|---|
| `ZERO_BALANCE_CODE` | `CHAR(2 BYTE)` | Không | 1 | Mã gốc từ Freddie Mac dùng cho lý do dư nợ về không hoặc khoản vay rời danh mục |
| `DESCRIPTION` | `VARCHAR2(160 CHAR)` | Không | — | Diễn giải mã |

## STRESS_SCENARIO

Cửa sổ dữ liệu chuyển nhóm dùng để hiệu chỉnh kịch bản

| Cột | Kiểu Oracle | Cho phép NULL | Vị trí khóa chính | Chú thích |
|---|---|---|---:|---|
| `SCENARIO_CODE` | `VARCHAR2(7 BYTE)` | Không | 1 | Mã kịch bản BASE, ADVERSE hoặc SEVERE |
| `ROLL_FROM` | `DATE` | Không | — | Tháng xuất phát đầu tiên của cửa sổ roll rate |
| `ROLL_THROUGH` | `DATE` | Không | — | Tháng xuất phát cuối cùng của cửa sổ roll rate |
| `DESCRIPTION` | `VARCHAR2(200 CHAR)` | Không | — | Mô tả giai đoạn lịch sử |

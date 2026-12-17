# Sơ đồ dữ liệu danh mục khoản vay

Sơ đồ thể hiện các khóa và một số chỉ tiêu chính. Chú thích đầy đủ của cột nằm trong `USER_COL_COMMENTS`.
`REF_DELINQ_BUCKET` cung cấp danh mục nhóm cho lớp phân tích. Nhóm tại một kỳ phụ thuộc vào cả tình trạng quá hạn và sự kiện kết thúc.

```mermaid
erDiagram
    LOAN ||--o{ LOAN_MONTH : "có lịch sử"
    LOAN ||--o| LOAN_TERMINATION : "có thể kết thúc"
    LOAN ||--o| LOAN_LOSS : "có thể ghi nhận tổn thất"
    LOAN_TERMINATION ||--o| LOAN_LOSS : "cho phép theo mã kết thúc"
    REF_YES_NO |o..o{ LOAN : "cờ có hoặc không khi giải ngân"
    REF_FIRST_TIME_HOMEBUYER |o..o{ LOAN : "mua nhà lần đầu"
    REF_OCCUPANCY |o..o{ LOAN : "mục đích sử dụng nhà"
    REF_CHANNEL |o..o{ LOAN : "kênh giải ngân"
    REF_AMORTIZATION_TYPE |o..o{ LOAN : "loại lãi suất"
    REF_STATE |o..o{ LOAN : "bang hoặc vùng lãnh thổ"
    REF_MSA_METRO_DIVISION |o..o{ LOAN : "vùng đô thị"
    REF_POSTAL_CODE |o..o{ LOAN : "vùng bưu chính"
    REF_PROPERTY_TYPE |o..o{ LOAN : "loại tài sản"
    REF_LOAN_PURPOSE |o..o{ LOAN : "mục đích vay"
    REF_SELLER |o..o{ LOAN : "bên bán khoản vay"
    REF_SPECIAL_ELIGIBILITY |o..o{ LOAN : "chương trình đủ điều kiện"
    REF_VALUATION_METHOD |o..o{ LOAN : "phương pháp định giá"
    REF_YES_NO |o..o{ LOAN_MONTH : "cờ có hoặc không theo tháng"
    REF_SERVICER |o..o{ LOAN_MONTH : "đơn vị quản lý theo tháng"
    REF_DELINQUENCY ||..o{ LOAN_MONTH : "mã gốc quá hạn"
    REF_MODIFICATION |o..o{ LOAN_MONTH : "điều chỉnh"
    REF_PAYMENT_DEFERRAL |o..o{ LOAN_MONTH : "hoãn thanh toán"
    REF_BORROWER_ASSISTANCE |o..o{ LOAN_MONTH : "chương trình hỗ trợ"
    REF_MI_CANCELLATION |o..o{ LOAN_MONTH : "hủy bảo hiểm thế chấp"
    REF_ZERO_BALANCE ||..o{ LOAN_TERMINATION : "lý do kết thúc"

    LOAN {
        NUMBER LOAN_ID PK
        VARCHAR2 LOAN_SEQ_NO UK
        NUMBER VINTAGE_YEAR
        NUMBER ORIG_UPB
        NUMBER CREDIT_SCORE
        CHAR FIRST_TIME_HOMEBUYER_FLAG FK
        CHAR MSA_METRO_DIVISION FK
        CHAR OCCUPANCY_STATUS FK
        CHAR CHANNEL FK
        CHAR PREPAYMENT_PENALTY_FLAG FK
        CHAR AMORTIZATION_TYPE FK
        CHAR PROPERTY_STATE FK
        CHAR PROPERTY_TYPE FK
        CHAR POSTAL_CODE FK
        CHAR LOAN_PURPOSE FK
        NUMBER SELLER_ID FK
        CHAR SUPER_CONFORMING_FLAG FK
        CHAR SPECIAL_ELIGIBILITY_PROGRAM FK
        CHAR HARP_INDICATOR FK
        CHAR PROPERTY_VALUATION_METHOD FK
        CHAR INTEREST_ONLY_INDICATOR FK
    }
    LOAN_MONTH {
        NUMBER LOAN_ID PK, FK
        DATE PERIOD PK
        NUMBER CURRENT_UPB
        VARCHAR2 DELINQ_CODE FK
        NUMBER DELINQ_MONTHS
        NUMBER LOAN_AGE
        NUMBER ELTV
        CHAR MOD_FLAG FK
        CHAR INTEREST_RATE_STEP_INDICATOR FK
        CHAR PAYMENT_DEFERRAL_FLAG FK
        CHAR DELINQUENCY_DUE_TO_DISASTER FK
        CHAR BORROWER_ASSISTANCE_PLAN FK
        CHAR MI_CANCELLATION_INDICATOR FK
        NUMBER SERVICER_ID FK
        NUMBER BANKRUPTCY_CRAMDOWN_COSTS
    }
    LOAN_TERMINATION {
        NUMBER LOAN_ID PK, FK
        CHAR ZERO_BALANCE_CODE FK
        DATE ZERO_BALANCE_DATE
        NUMBER REMOVAL_UPB
        NUMBER LOSS_ELIGIBLE_LOAN_ID UK
    }
    LOAN_LOSS {
        NUMBER LOAN_ID PK, FK
        NUMBER TOTAL_EXPENSES
        NUMBER ACTUAL_LOSS
    }
    REF_YES_NO {
        CHAR FLAG_CODE PK
    }
    REF_FIRST_TIME_HOMEBUYER {
        CHAR HOMEBUYER_CODE PK
    }
    REF_OCCUPANCY {
        CHAR OCCUPANCY_CODE PK
    }
    REF_CHANNEL {
        CHAR CHANNEL_CODE PK
    }
    REF_AMORTIZATION_TYPE {
        CHAR AMORTIZATION_CODE PK
    }
    REF_STATE {
        CHAR STATE_CODE PK
    }
    REF_MSA_METRO_DIVISION {
        CHAR MSA_CODE PK
    }
    REF_POSTAL_CODE {
        CHAR POSTAL_CODE PK
    }
    REF_PROPERTY_TYPE {
        CHAR PROPERTY_TYPE_CODE PK
    }
    REF_LOAN_PURPOSE {
        CHAR PURPOSE_CODE PK
    }
    REF_SELLER {
        NUMBER SELLER_ID PK
        VARCHAR2 SELLER_NAME UK
    }
    REF_SERVICER {
        NUMBER SERVICER_ID PK
        VARCHAR2 SERVICER_NAME UK
    }
    REF_SPECIAL_ELIGIBILITY {
        CHAR PROGRAM_CODE PK
    }
    REF_VALUATION_METHOD {
        CHAR METHOD_CODE PK
    }
    REF_DELINQUENCY {
        VARCHAR2 DELINQ_CODE PK
    }
    REF_DELINQ_BUCKET {
        VARCHAR2 BUCKET_CODE PK
    }
    REF_MODIFICATION {
        CHAR MOD_FLAG PK
    }
    REF_PAYMENT_DEFERRAL {
        CHAR DEFERRAL_CODE PK
    }
    REF_BORROWER_ASSISTANCE {
        CHAR ASSISTANCE_CODE PK
    }
    REF_MI_CANCELLATION {
        CHAR MI_CANCELLATION_CODE PK
    }
    REF_ZERO_BALANCE {
        CHAR ZERO_BALANCE_CODE PK
    }
    LOAN ||--o{ COLLECTION_QUEUE : "được xếp hàng thu nợ"
    REF_COLLECTION_STRATEGY ||--o| COLLECTION_CAPACITY : "năng lực theo chiến lược"
    COLLECTION_CAPACITY ||--o{ COLLECTION_QUEUE : "giới hạn số khoản mỗi chiến lược"
    REF_COLLECTION_STRATEGY {
        VARCHAR2 STRATEGY_CODE PK
    }
```

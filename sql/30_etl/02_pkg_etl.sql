CREATE OR REPLACE PACKAGE PKG_ETL AS
    -- Nạp tệp và hoàn tất giao dịch của một lứa.
    PROCEDURE load_orig(p_vintage IN PLS_INTEGER);
    PROCEDURE load_perf(p_vintage IN PLS_INTEGER);
    PROCEDURE gather_stats;

    -- Caller quản lý giao dịch đích và các dòng lỗi mang nhãn lần nạp.
    PROCEDURE apply_orig(p_vintage IN PLS_INTEGER, p_error_tag IN VARCHAR2, p_loaded OUT PLS_INTEGER);
    PROCEDURE apply_perf(p_vintage IN PLS_INTEGER, p_error_tag IN VARCHAR2, p_loaded OUT PLS_INTEGER);
END PKG_ETL;
/

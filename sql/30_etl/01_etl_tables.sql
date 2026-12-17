CREATE GLOBAL TEMPORARY TABLE IF NOT EXISTS ETL_ORIG_INPUT
ON COMMIT PRESERVE ROWS
AS SELECT e.*, CAST(NULL AS NUMBER) AS SOURCE_ROW FROM EXT_ORIG e WHERE 1 = 0;

CREATE GLOBAL TEMPORARY TABLE IF NOT EXISTS ETL_PERF_INPUT
ON COMMIT PRESERVE ROWS
AS SELECT e.*, CAST(NULL AS NUMBER) AS SOURCE_ROW FROM EXT_PERF e WHERE 1 = 0;

CREATE TABLE IF NOT EXISTS ETL_RUN_LOG (
    RUN_ID NUMBER GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    STEP VARCHAR2(20) NOT NULL,
    VINTAGE NUMBER(4),
    STATUS VARCHAR2(7) NOT NULL,
    ROWS_PROCESSED NUMBER,
    STARTED_AT TIMESTAMP WITH TIME ZONE NOT NULL,
    ENDED_AT TIMESTAMP WITH TIME ZONE NOT NULL,
    MESSAGE VARCHAR2(2000 CHAR),
    CONSTRAINT CK_ETL_RUN_STATUS CHECK (STATUS IN ('SUCCESS', 'FAILED'))
);

COMMENT ON TABLE ETL_ORIG_INPUT IS 'Dữ liệu giải ngân của một lứa, riêng theo phiên nạp';
COMMENT ON TABLE ETL_PERF_INPUT IS 'Dữ liệu lịch sử của một lứa, riêng theo phiên nạp';
COMMENT ON TABLE ETL_RUN_LOG IS 'Kết quả từng lần nạp và thu thập thống kê';
COMMENT ON COLUMN ETL_RUN_LOG.RUN_ID IS 'Định danh lần ghi nhật ký';
COMMENT ON COLUMN ETL_RUN_LOG.STEP IS 'Bước nạp hoặc thu thập thống kê';
COMMENT ON COLUMN ETL_RUN_LOG.VINTAGE IS 'Lứa theo năm trên tên tệp nguồn';
COMMENT ON COLUMN ETL_RUN_LOG.STATUS IS 'Kết quả sau khi kết thúc giao dịch';
COMMENT ON COLUMN ETL_RUN_LOG.ROWS_PROCESSED IS 'Số dòng đích ghi thành công';
COMMENT ON COLUMN ETL_RUN_LOG.STARTED_AT IS 'Thời điểm bắt đầu';
COMMENT ON COLUMN ETL_RUN_LOG.ENDED_AT IS 'Thời điểm kết thúc';
COMMENT ON COLUMN ETL_RUN_LOG.MESSAGE IS 'Số dòng đối chiếu hoặc thông tin lỗi';

BEGIN
    FOR item IN (
        SELECT table_name FROM user_tables
        WHERE table_name IN ('ETL_ORIG_INPUT', 'ETL_PERF_INPUT')
        AND table_name NOT IN (
            SELECT table_name FROM user_constraints WHERE constraint_type = 'P'
        )
    ) LOOP
        EXECUTE IMMEDIATE 'ALTER TABLE ' || item.table_name || ' ADD PRIMARY KEY (SOURCE_ROW)';
    END LOOP;

    FOR item IN (
        SELECT table_name, column_name FROM user_tab_columns
        WHERE table_name IN ('ETL_ORIG_INPUT', 'ETL_PERF_INPUT')
    ) LOOP
        EXECUTE IMMEDIATE 'COMMENT ON COLUMN ' || item.table_name || '.' || item.column_name
            || CASE WHEN item.column_name = 'SOURCE_ROW' THEN ' IS ''Thứ tự dòng khi đọc tệp'''
                    ELSE ' IS ''Trường nguồn ' || item.column_name || '''' END;
    END LOOP;

    FOR item IN (
        SELECT table_name FROM user_tables
        WHERE table_name IN ('LOAN', 'LOAN_MONTH')
          AND 'ERR$_' || table_name NOT IN (SELECT table_name FROM user_tables)
    ) LOOP
        DBMS_ERRLOG.CREATE_ERROR_LOG(item.table_name);
    END LOOP;
END;
/

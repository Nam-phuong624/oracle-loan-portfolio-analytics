CREATE OR REPLACE PACKAGE BODY PKG_ETL AS
    PROCEDURE log_run(
        p_step VARCHAR2, p_vintage PLS_INTEGER, p_status VARCHAR2,
        p_rows PLS_INTEGER, p_started TIMESTAMP WITH TIME ZONE, p_message VARCHAR2
    ) IS
        PRAGMA AUTONOMOUS_TRANSACTION;
    BEGIN
        INSERT INTO etl_run_log (step, vintage, status, rows_processed, started_at, ended_at, message)
        VALUES (p_step, p_vintage, p_status, p_rows, p_started, SYSTIMESTAMP, SUBSTR(p_message, 1, 2000));
        COMMIT;
    END log_run;

    PROCEDURE apply_orig(p_vintage IN PLS_INTEGER, p_error_tag IN VARCHAR2, p_loaded OUT PLS_INTEGER) IS
    BEGIN
        LOCK TABLE loan IN SHARE ROW EXCLUSIVE MODE;

        MERGE INTO ref_state r
        USING (SELECT DISTINCT property_state FROM etl_orig_input WHERE property_state IS NOT NULL) o
        ON (r.state_code = o.property_state)
        WHEN NOT MATCHED THEN INSERT (state_code) VALUES (o.property_state);

        MERGE INTO ref_msa_metro_division r
        USING (SELECT DISTINCT msa_metro_division FROM etl_orig_input WHERE msa_metro_division IS NOT NULL) o
        ON (r.msa_code = o.msa_metro_division)
        WHEN NOT MATCHED THEN INSERT (msa_code) VALUES (o.msa_metro_division);

        MERGE INTO ref_postal_code r
        USING (SELECT DISTINCT postal_code FROM etl_orig_input WHERE postal_code <> '000') o
        ON (r.postal_code = o.postal_code)
        WHEN NOT MATCHED THEN INSERT (postal_code) VALUES (o.postal_code);

        MERGE INTO ref_seller r
        USING (SELECT DISTINCT seller_name FROM etl_orig_input WHERE seller_name IS NOT NULL) o
        ON (r.seller_name = o.seller_name)
        WHEN NOT MATCHED THEN INSERT (seller_name) VALUES (o.seller_name);

        MERGE INTO loan l
        USING (
            SELECT
                o.LOAN_SEQ_NO AS LOAN_SEQ_NO,
                p_vintage AS VINTAGE_YEAR,
                TO_NUMBER(NULLIF(o.CREDIT_SCORE, '9999'), '999999999999999999990D999999999', 'NLS_NUMERIC_CHARACTERS=''.,''') AS CREDIT_SCORE,
                TO_DATE(o.FIRST_PAYMENT_DATE, 'FXYYYYMM') AS FIRST_PAYMENT_DATE,
                NULLIF(o.FIRST_TIME_HOMEBUYER_FLAG, '9') AS FIRST_TIME_HOMEBUYER_FLAG,
                TO_DATE(o.MATURITY_DATE, 'FXYYYYMM') AS MATURITY_DATE,
                o.MSA_METRO_DIVISION AS MSA_METRO_DIVISION,
                TO_NUMBER(NULLIF(o.MI_PCT, '999'), '999999999999999999990D999999999', 'NLS_NUMERIC_CHARACTERS=''.,''') AS MI_PCT,
                TO_NUMBER(NULLIF(o.NUM_UNITS, '99'), '999999999999999999990D999999999', 'NLS_NUMERIC_CHARACTERS=''.,''') AS NUM_UNITS,
                NULLIF(o.OCCUPANCY_STATUS, '9') AS OCCUPANCY_STATUS,
                TO_NUMBER(NULLIF(o.ORIG_CLTV, '999'), '999999999999999999990D999999999', 'NLS_NUMERIC_CHARACTERS=''.,''') AS ORIG_CLTV,
                TO_NUMBER(NULLIF(o.ORIG_DTI, '999'), '999999999999999999990D999999999', 'NLS_NUMERIC_CHARACTERS=''.,''') AS ORIG_DTI,
                TO_NUMBER(o.ORIG_UPB, '999999999999999999990D999999999', 'NLS_NUMERIC_CHARACTERS=''.,''') AS ORIG_UPB,
                TO_NUMBER(NULLIF(o.ORIG_LTV, '999'), '999999999999999999990D999999999', 'NLS_NUMERIC_CHARACTERS=''.,''') AS ORIG_LTV,
                TO_NUMBER(o.ORIG_RATE, '999999999999999999990D999999999', 'NLS_NUMERIC_CHARACTERS=''.,''') AS ORIG_RATE,
                NULLIF(o.CHANNEL, '9') AS CHANNEL,
                o.PREPAYMENT_PENALTY_FLAG AS PREPAYMENT_PENALTY_FLAG,
                o.AMORTIZATION_TYPE AS AMORTIZATION_TYPE,
                o.PROPERTY_STATE AS PROPERTY_STATE,
                NULLIF(o.PROPERTY_TYPE, '99') AS PROPERTY_TYPE,
                NULLIF(o.POSTAL_CODE, '000') AS POSTAL_CODE,
                NULLIF(o.LOAN_PURPOSE, '9') AS LOAN_PURPOSE,
                TO_NUMBER(o.ORIG_TERM, '999999999999999999990D999999999', 'NLS_NUMERIC_CHARACTERS=''.,''') AS ORIG_TERM,
                TO_NUMBER(NULLIF(o.NUM_BORROWERS, '99'), '999999999999999999990D999999999', 'NLS_NUMERIC_CHARACTERS=''.,''') AS NUM_BORROWERS,
                s.seller_id AS SELLER_ID,
                o.SUPER_CONFORMING_FLAG AS SUPER_CONFORMING_FLAG,
                o.PRE_HARP_LOAN_SEQ_NO AS PRE_HARP_LOAN_SEQ_NO,
                o.SPECIAL_ELIGIBILITY_PROGRAM AS SPECIAL_ELIGIBILITY_PROGRAM,
                o.HARP_INDICATOR AS HARP_INDICATOR,
                NULLIF(o.PROPERTY_VALUATION_METHOD, '7') AS PROPERTY_VALUATION_METHOD,
                o.INTEREST_ONLY_INDICATOR AS INTEREST_ONLY_INDICATOR,
                TO_NUMBER(NULLIF(o.VANTAGESCORE_4, '9999'), '999999999999999999990D999999999', 'NLS_NUMERIC_CHARACTERS=''.,''') AS VANTAGESCORE_4
            FROM etl_orig_input o
            LEFT JOIN ref_seller s ON s.seller_name = o.seller_name
        ) o
        ON (l.loan_seq_no = o.loan_seq_no)
        WHEN MATCHED THEN UPDATE SET
            l.CREDIT_SCORE = o.CREDIT_SCORE,
            l.FIRST_PAYMENT_DATE = o.FIRST_PAYMENT_DATE,
            l.FIRST_TIME_HOMEBUYER_FLAG = o.FIRST_TIME_HOMEBUYER_FLAG,
            l.MATURITY_DATE = o.MATURITY_DATE,
            l.MSA_METRO_DIVISION = o.MSA_METRO_DIVISION,
            l.MI_PCT = o.MI_PCT,
            l.NUM_UNITS = o.NUM_UNITS,
            l.OCCUPANCY_STATUS = o.OCCUPANCY_STATUS,
            l.ORIG_CLTV = o.ORIG_CLTV,
            l.ORIG_DTI = o.ORIG_DTI,
            l.ORIG_UPB = o.ORIG_UPB,
            l.ORIG_LTV = o.ORIG_LTV,
            l.ORIG_RATE = o.ORIG_RATE,
            l.CHANNEL = o.CHANNEL,
            l.PREPAYMENT_PENALTY_FLAG = o.PREPAYMENT_PENALTY_FLAG,
            l.AMORTIZATION_TYPE = o.AMORTIZATION_TYPE,
            l.PROPERTY_STATE = o.PROPERTY_STATE,
            l.PROPERTY_TYPE = o.PROPERTY_TYPE,
            l.POSTAL_CODE = o.POSTAL_CODE,
            l.LOAN_PURPOSE = o.LOAN_PURPOSE,
            l.ORIG_TERM = o.ORIG_TERM,
            l.NUM_BORROWERS = o.NUM_BORROWERS,
            l.SELLER_ID = o.SELLER_ID,
            l.SUPER_CONFORMING_FLAG = o.SUPER_CONFORMING_FLAG,
            l.PRE_HARP_LOAN_SEQ_NO = o.PRE_HARP_LOAN_SEQ_NO,
            l.SPECIAL_ELIGIBILITY_PROGRAM = o.SPECIAL_ELIGIBILITY_PROGRAM,
            l.HARP_INDICATOR = o.HARP_INDICATOR,
            l.PROPERTY_VALUATION_METHOD = o.PROPERTY_VALUATION_METHOD,
            l.INTEREST_ONLY_INDICATOR = o.INTEREST_ONLY_INDICATOR,
            l.VANTAGESCORE_4 = o.VANTAGESCORE_4
        WHERE l.vintage_year = p_vintage
        WHEN NOT MATCHED THEN INSERT (
            LOAN_SEQ_NO, VINTAGE_YEAR, CREDIT_SCORE, FIRST_PAYMENT_DATE, FIRST_TIME_HOMEBUYER_FLAG,
            MATURITY_DATE, MSA_METRO_DIVISION, MI_PCT, NUM_UNITS, OCCUPANCY_STATUS, ORIG_CLTV, ORIG_DTI,
            ORIG_UPB, ORIG_LTV, ORIG_RATE, CHANNEL, PREPAYMENT_PENALTY_FLAG, AMORTIZATION_TYPE,
            PROPERTY_STATE, PROPERTY_TYPE, POSTAL_CODE, LOAN_PURPOSE, ORIG_TERM, NUM_BORROWERS,
            SELLER_ID, SUPER_CONFORMING_FLAG, PRE_HARP_LOAN_SEQ_NO, SPECIAL_ELIGIBILITY_PROGRAM,
            HARP_INDICATOR, PROPERTY_VALUATION_METHOD, INTEREST_ONLY_INDICATOR, VANTAGESCORE_4
        ) VALUES (
            o.LOAN_SEQ_NO, o.VINTAGE_YEAR, o.CREDIT_SCORE, o.FIRST_PAYMENT_DATE,
            o.FIRST_TIME_HOMEBUYER_FLAG, o.MATURITY_DATE, o.MSA_METRO_DIVISION, o.MI_PCT, o.NUM_UNITS,
            o.OCCUPANCY_STATUS, o.ORIG_CLTV, o.ORIG_DTI, o.ORIG_UPB, o.ORIG_LTV, o.ORIG_RATE, o.CHANNEL,
            o.PREPAYMENT_PENALTY_FLAG, o.AMORTIZATION_TYPE, o.PROPERTY_STATE, o.PROPERTY_TYPE,
            o.POSTAL_CODE, o.LOAN_PURPOSE, o.ORIG_TERM, o.NUM_BORROWERS, o.SELLER_ID,
            o.SUPER_CONFORMING_FLAG, o.PRE_HARP_LOAN_SEQ_NO, o.SPECIAL_ELIGIBILITY_PROGRAM,
            o.HARP_INDICATOR, o.PROPERTY_VALUATION_METHOD, o.INTEREST_ONLY_INDICATOR, o.VANTAGESCORE_4
        )
        LOG ERRORS INTO err$_loan (p_error_tag) REJECT LIMIT UNLIMITED;
        p_loaded := SQL%ROWCOUNT;
    END apply_orig;

    PROCEDURE apply_perf(p_vintage IN PLS_INTEGER, p_error_tag IN VARCHAR2, p_loaded OUT PLS_INTEGER) IS
        v_has_source PLS_INTEGER;
    BEGIN
        SELECT COUNT(*) INTO v_has_source FROM etl_perf_input WHERE ROWNUM = 1;
        IF v_has_source = 0 THEN
            RAISE_APPLICATION_ERROR(-20033, 'Empty performance input');
        END IF;
        LOCK TABLE loan IN SHARE ROW EXCLUSIVE MODE;

        MERGE INTO ref_servicer r
        USING (SELECT DISTINCT servicer_name FROM etl_perf_input WHERE servicer_name IS NOT NULL) p
        ON (r.servicer_name = p.servicer_name)
        WHEN NOT MATCHED THEN INSERT (servicer_name) VALUES (p.servicer_name);

        DELETE FROM loan_loss WHERE loan_id IN (SELECT loan_id FROM loan WHERE vintage_year = p_vintage);
        DELETE FROM loan_termination WHERE loan_id IN (SELECT loan_id FROM loan WHERE vintage_year = p_vintage);
        DELETE FROM loan_month WHERE loan_id IN (SELECT loan_id FROM loan WHERE vintage_year = p_vintage);

        -- Khóa ngoại khiến Oracle ghi theo đường thông thường ở bảng đích.
        INSERT /*+ APPEND */ INTO loan_month (
            LOAN_ID, PERIOD, CURRENT_UPB, DELINQ_CODE, LOAN_AGE, REMAINING_MONTHS,
            DEFECT_SETTLEMENT_DATE, MOD_FLAG, CURRENT_RATE, NON_INTEREST_BEARING_UPB,
            LAST_PAID_INSTALLMENT_DATE, CUM_MOD_COSTS, INTEREST_RATE_STEP_INDICATOR,
            PAYMENT_DEFERRAL_FLAG, ELTV, DELINQUENCY_DUE_TO_DISASTER, BORROWER_ASSISTANCE_PLAN,
            CURRENT_PERIOD_MOD_COSTS, INTEREST_BEARING_UPB, MI_CANCELLATION_INDICATOR, SERVICER_ID,
            BANKRUPTCY_CRAMDOWN_COSTS
        )
        SELECT
            l.loan_id,
            TO_DATE(p.reporting_period, 'FXYYYYMM'),
            TO_NUMBER(p.CURRENT_UPB, '999999999999999999990D999999999', 'NLS_NUMERIC_CHARACTERS=''.,'''),
            p.DELINQ_CODE,
            TO_NUMBER(p.LOAN_AGE, '999999999999999999990D999999999', 'NLS_NUMERIC_CHARACTERS=''.,'''),
            TO_NUMBER(p.REMAINING_MONTHS, '999999999999999999990D999999999', 'NLS_NUMERIC_CHARACTERS=''.,'''),
            TO_DATE(p.DEFECT_SETTLEMENT_DATE, 'FXYYYYMM'),
            p.MOD_FLAG,
            TO_NUMBER(p.CURRENT_RATE, '999999999999999999990D999999999', 'NLS_NUMERIC_CHARACTERS=''.,'''),
            TO_NUMBER(p.NON_INTEREST_BEARING_UPB, '999999999999999999990D999999999', 'NLS_NUMERIC_CHARACTERS=''.,'''),
            TO_DATE(p.LAST_PAID_INSTALLMENT_DATE, 'FXYYYYMM'),
            TO_NUMBER(p.CUM_MOD_COSTS, '999999999999999999990D999999999', 'NLS_NUMERIC_CHARACTERS=''.,'''),
            p.INTEREST_RATE_STEP_INDICATOR,
            p.PAYMENT_DEFERRAL_FLAG,
            TO_NUMBER(NULLIF(p.ELTV, '999'), '999999999999999999990D999999999', 'NLS_NUMERIC_CHARACTERS=''.,'''),
            p.DELINQUENCY_DUE_TO_DISASTER,
            p.BORROWER_ASSISTANCE_PLAN,
            TO_NUMBER(p.CURRENT_PERIOD_MOD_COSTS, '999999999999999999990D999999999', 'NLS_NUMERIC_CHARACTERS=''.,'''),
            TO_NUMBER(p.INTEREST_BEARING_UPB, '999999999999999999990D999999999', 'NLS_NUMERIC_CHARACTERS=''.,'''),
            NULLIF(p.MI_CANCELLATION_INDICATOR, '7'),
            s.servicer_id,
            TO_NUMBER(p.BANKRUPTCY_CRAMDOWN_COSTS, '999999999999999999990D999999999', 'NLS_NUMERIC_CHARACTERS=''.,''')
        FROM etl_perf_input p
        LEFT JOIN loan l ON l.loan_seq_no = p.loan_seq_no AND l.vintage_year = p_vintage
        LEFT JOIN ref_servicer s ON s.servicer_name = p.servicer_name
        ORDER BY p.reporting_period, l.loan_id, p.source_row
        LOG ERRORS INTO err$_loan_month (p_error_tag) REJECT LIMIT UNLIMITED;
        p_loaded := SQL%ROWCOUNT;

        INSERT INTO loan_termination (loan_id, zero_balance_code, zero_balance_date, removal_upb)
        SELECT loan_id, zero_balance_code, zero_balance_date, removal_upb
        FROM (
            SELECT l.loan_id, p.zero_balance_code,
                   TO_DATE(p.zero_balance_date, 'FXYYYYMM') AS zero_balance_date,
                   TO_NUMBER(p.removal_upb, '999999999999999999990D999999999', 'NLS_NUMERIC_CHARACTERS=''.,''') AS removal_upb,
                   ROW_NUMBER() OVER (
                       PARTITION BY l.loan_id ORDER BY p.reporting_period DESC, p.source_row
                   ) AS pos
            FROM etl_perf_input p
            JOIN loan l ON l.loan_seq_no = p.loan_seq_no AND l.vintage_year = p_vintage
            JOIN loan_month m ON m.loan_id = l.loan_id AND m.period = TO_DATE(p.reporting_period, 'FXYYYYMM')
            WHERE p.zero_balance_code IS NOT NULL
        )
        WHERE pos = 1;

        INSERT INTO loan_loss (
            loan_id, MI_RECOVERIES, NET_SALES_PROCEEDS, NON_MI_RECOVERIES, TOTAL_EXPENSES, LEGAL_COSTS,
            MAINTENANCE_PRESERVATION_COSTS, TAXES_AND_INSURANCE, MISC_EXPENSES,
            DELINQUENT_ACCRUED_INTEREST, ACTUAL_LOSS
        )
        SELECT
            loan_id, MI_RECOVERIES, NET_SALES_PROCEEDS, NON_MI_RECOVERIES, TOTAL_EXPENSES, LEGAL_COSTS,
            MAINTENANCE_PRESERVATION_COSTS, TAXES_AND_INSURANCE, MISC_EXPENSES,
            DELINQUENT_ACCRUED_INTEREST, ACTUAL_LOSS
        FROM (
            SELECT t.loan_id,
                TO_NUMBER(p.MI_RECOVERIES, '999999999999999999990D999999999', 'NLS_NUMERIC_CHARACTERS=''.,''') AS MI_RECOVERIES,
                TO_NUMBER(p.NET_SALES_PROCEEDS, '999999999999999999990D999999999', 'NLS_NUMERIC_CHARACTERS=''.,''') AS NET_SALES_PROCEEDS,
                TO_NUMBER(p.NON_MI_RECOVERIES, '999999999999999999990D999999999', 'NLS_NUMERIC_CHARACTERS=''.,''') AS NON_MI_RECOVERIES,
                TO_NUMBER(p.TOTAL_EXPENSES, '999999999999999999990D999999999', 'NLS_NUMERIC_CHARACTERS=''.,''') AS TOTAL_EXPENSES,
                TO_NUMBER(p.LEGAL_COSTS, '999999999999999999990D999999999', 'NLS_NUMERIC_CHARACTERS=''.,''') AS LEGAL_COSTS,
                TO_NUMBER(p.MAINTENANCE_PRESERVATION_COSTS, '999999999999999999990D999999999', 'NLS_NUMERIC_CHARACTERS=''.,''') AS MAINTENANCE_PRESERVATION_COSTS,
                TO_NUMBER(p.TAXES_AND_INSURANCE, '999999999999999999990D999999999', 'NLS_NUMERIC_CHARACTERS=''.,''') AS TAXES_AND_INSURANCE,
                TO_NUMBER(p.MISC_EXPENSES, '999999999999999999990D999999999', 'NLS_NUMERIC_CHARACTERS=''.,''') AS MISC_EXPENSES,
                TO_NUMBER(p.DELINQUENT_ACCRUED_INTEREST, '999999999999999999990D999999999', 'NLS_NUMERIC_CHARACTERS=''.,''') AS DELINQUENT_ACCRUED_INTEREST,
                TO_NUMBER(p.ACTUAL_LOSS, '999999999999999999990D999999999', 'NLS_NUMERIC_CHARACTERS=''.,''') AS ACTUAL_LOSS,
                ROW_NUMBER() OVER (
                    PARTITION BY t.loan_id ORDER BY p.reporting_period DESC, p.source_row
                ) AS pos
            FROM etl_perf_input p
            JOIN loan l ON l.loan_seq_no = p.loan_seq_no AND l.vintage_year = p_vintage
            JOIN loan_termination t ON t.loss_eligible_loan_id = l.loan_id
                AND t.zero_balance_code = p.zero_balance_code
                AND t.zero_balance_date = TO_DATE(p.zero_balance_date, 'FXYYYYMM')
            JOIN loan_month m ON m.loan_id = l.loan_id AND m.period = TO_DATE(p.reporting_period, 'FXYYYYMM')
        )
        WHERE pos = 1;
    END apply_perf;

    PROCEDURE load_file(p_feed VARCHAR2, p_vintage PLS_INTEGER) IS
        v_started TIMESTAMP WITH TIME ZONE := SYSTIMESTAMP;
        v_tag VARCHAR2(4) := TO_CHAR(p_vintage, 'FM0000');
        v_step VARCHAR2(20) := CASE p_feed WHEN 'ORIG' THEN 'LOAN' ELSE 'LOAN_MONTH' END;
        v_location VARCHAR2(32) := 'sample_' || LOWER(p_feed) || '_' || v_tag || '.txt';
        v_stage VARCHAR2(30) := 'ETL_' || p_feed || '_INPUT';
        v_error_table VARCHAR2(30) := 'ERR$_' || v_step;
        v_attempt_tag VARCHAR2(37) := v_tag || ':' || RAWTOHEX(SYS_GUID());
        v_source PLS_INTEGER;
        v_loaded PLS_INTEGER;
        v_rejected PLS_INTEGER;
        v_registered PLS_INTEGER;
        v_bytes NUMBER;
        v_error VARCHAR2(4000);
    BEGIN
        IF p_vintage IS NULL OR p_vintage NOT BETWEEN 1999 AND 9999 THEN
            RAISE_APPLICATION_ERROR(-20031, 'Invalid vintage');
        END IF;

        SELECT COUNT(*) INTO v_registered
        FROM user_external_locations
        WHERE table_name = 'EXT_' || p_feed AND location = v_location;
        IF v_registered != 1 THEN
            RAISE_APPLICATION_ERROR(-20032, 'File is not registered: ' || v_location);
        END IF;

        EXECUTE IMMEDIATE 'TRUNCATE TABLE ' || v_stage;
        EXECUTE IMMEDIATE 'INSERT /*+ APPEND */ INTO ' || v_stage
            || ' SELECT e.*, ROWNUM FROM EXT_' || p_feed
            || ' EXTERNAL MODIFY (LOCATION (' || DBMS_ASSERT.ENQUOTE_LITERAL(v_location) || ')) e';
        v_source := SQL%ROWCOUNT;
        COMMIT;

        IF v_source = 0 THEN
            RAISE_APPLICATION_ERROR(-20033, 'Empty source: ' || v_location);
        END IF;

        IF p_feed = 'ORIG' THEN
            apply_orig(p_vintage, v_attempt_tag, v_loaded);
        ELSE
            apply_perf(p_vintage, v_attempt_tag, v_loaded);
        END IF;
        EXECUTE IMMEDIATE 'SELECT COUNT(*) FROM ' || v_error_table || ' WHERE ora_err_tag$ = :tag'
            INTO v_rejected USING v_attempt_tag;

        IF v_loaded + v_rejected != v_source OR v_rejected > v_source * 0.001 THEN
            RAISE_APPLICATION_ERROR(-20034, 'Source reconciliation failed: source=' || v_source
                || ', loaded=' || v_loaded || ', rejected=' || v_rejected);
        END IF;

        SELECT NVL(SUM(bytes), 0) INTO v_bytes FROM user_segments;
        IF v_bytes > 10 * POWER(1024, 3) THEN
            RAISE_APPLICATION_ERROR(-20035, 'Schema allocation exceeds 10 GiB: ' || v_bytes);
        END IF;

        -- Oracle giữ các dòng LOG ERRORS qua rollback. Chỉ công bố lỗi của lần nạp đã commit.
        EXECUTE IMMEDIATE 'DELETE FROM ' || v_error_table
            || ' WHERE ora_err_tag$ = :vintage OR (ora_err_tag$ LIKE :prefix AND ora_err_tag$ <> :attempt)'
            USING v_tag, v_tag || ':%', v_attempt_tag;
        EXECUTE IMMEDIATE 'UPDATE ' || v_error_table
            || ' SET ora_err_tag$ = :vintage WHERE ora_err_tag$ = :attempt'
            USING v_tag, v_attempt_tag;
        COMMIT;
        log_run(v_step, p_vintage, 'SUCCESS', v_loaded, v_started,
            'source=' || v_source || ', rejected=' || v_rejected || ', bytes=' || v_bytes);
        EXECUTE IMMEDIATE 'TRUNCATE TABLE ' || v_stage;
    EXCEPTION
        WHEN OTHERS THEN
            v_error := SQLERRM || CHR(10) || DBMS_UTILITY.FORMAT_ERROR_BACKTRACE;
            ROLLBACK;
            log_run(v_step, p_vintage, 'FAILED', NULL, v_started, v_error);
            EXECUTE IMMEDIATE 'DELETE FROM ' || v_error_table || ' WHERE ora_err_tag$ = :tag'
                USING v_attempt_tag;
            COMMIT;
            RAISE;
    END load_file;

    PROCEDURE load_orig(p_vintage IN PLS_INTEGER) IS
    BEGIN
        load_file('ORIG', p_vintage);
    END load_orig;

    PROCEDURE load_perf(p_vintage IN PLS_INTEGER) IS
    BEGIN
        load_file('PERF', p_vintage);
    END load_perf;

    PROCEDURE gather_stats IS
        v_started TIMESTAMP WITH TIME ZONE := SYSTIMESTAMP;
    BEGIN
        FOR item IN (
            SELECT table_name FROM user_tables
            WHERE table_name LIKE 'REF\_%' ESCAPE '\'
               OR table_name IN ('LOAN', 'LOAN_MONTH', 'LOAN_TERMINATION', 'LOAN_LOSS')
        ) LOOP
            DBMS_STATS.GATHER_TABLE_STATS(USER, item.table_name, cascade => TRUE);
        END LOOP;
        log_run('STATS', NULL, 'SUCCESS', NULL, v_started, NULL);
    EXCEPTION
        WHEN OTHERS THEN
            log_run('STATS', NULL, 'FAILED', NULL, v_started, SQLERRM);
            RAISE;
    END gather_stats;
END PKG_ETL;
/

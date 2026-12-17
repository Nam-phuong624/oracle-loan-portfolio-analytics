CREATE TABLE IF NOT EXISTS collection_model (
    training_period DATE PRIMARY KEY,
    intercept NUMBER NOT NULL,
    delinquency NUMBER NOT NULL,
    prior_delinquency NUMBER NOT NULL,
    recent_peak NUMBER NOT NULL,
    credit_risk NUMBER NOT NULL,
    leverage NUMBER NOT NULL,
    age_years NUMBER NOT NULL,
    modified NUMBER NOT NULL,
    missing_prior NUMBER NOT NULL,
    CONSTRAINT ck_col_model_month CHECK (training_period = TRUNC(training_period, 'MM'))
);

CREATE TABLE IF NOT EXISTS collection_score (
    period DATE NOT NULL,
    loan_id NUMBER(10) NOT NULL REFERENCES loan (loan_id),
    pd_6m NUMBER(15,14) NOT NULL,
    outcome_d90_6m NUMBER(1),
    training_period DATE NOT NULL REFERENCES collection_model (training_period),
    CONSTRAINT pk_collection_score PRIMARY KEY (period, loan_id),
    CONSTRAINT ck_col_score_month CHECK (period = TRUNC(period, 'MM')),
    CONSTRAINT ck_col_pd CHECK (pd_6m BETWEEN 0 AND 1),
    CONSTRAINT ck_col_outcome CHECK (outcome_d90_6m IN (0, 1))
);

CREATE INDEX IF NOT EXISTS ix_col_score_loan ON collection_score (loan_id);
CREATE INDEX IF NOT EXISTS ix_col_score_model ON collection_score (training_period);

CREATE TABLE IF NOT EXISTS ref_collection_strategy (
    strategy_code VARCHAR2(12) PRIMARY KEY,
    description VARCHAR2(150) NOT NULL
);

CREATE TABLE IF NOT EXISTS collection_capacity (
    strategy_code VARCHAR2(12) PRIMARY KEY REFERENCES ref_collection_strategy (strategy_code),
    capacity NUMBER(8) NOT NULL,
    CONSTRAINT ck_col_capacity CHECK (capacity >= 0)
);

CREATE TABLE IF NOT EXISTS collection_queue (
    period DATE NOT NULL,
    loan_id NUMBER(10) NOT NULL REFERENCES loan (loan_id),
    priority_rank NUMBER(8) NOT NULL,
    strategy_code VARCHAR2(12) NOT NULL REFERENCES collection_capacity (strategy_code),
    expected_loss NUMBER(14,2) NOT NULL,
    status VARCHAR2(12) DEFAULT 'PENDING' NOT NULL,
    CONSTRAINT pk_collection_queue PRIMARY KEY (period, loan_id),
    CONSTRAINT uq_col_queue_rank UNIQUE (period, priority_rank),
    CONSTRAINT ck_col_queue_rank CHECK (priority_rank > 0),
    CONSTRAINT ck_col_queue_month CHECK (period = TRUNC(period, 'MM')),
    CONSTRAINT ck_col_expected_loss CHECK (expected_loss >= 0),
    CONSTRAINT ck_col_queue_status CHECK (status IN ('PENDING', 'IN_PROGRESS', 'DONE', 'CANCELLED'))
);

CREATE INDEX IF NOT EXISTS ix_col_queue_loan ON collection_queue (loan_id);
CREATE INDEX IF NOT EXISTS ix_col_queue_strategy ON collection_queue (strategy_code);

CREATE TABLE IF NOT EXISTS collection_queue_audit (
    audit_id NUMBER GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    period DATE NOT NULL,
    loan_id NUMBER(10) NOT NULL,
    old_status VARCHAR2(12) NOT NULL,
    new_status VARCHAR2(12) NOT NULL,
    changed_by VARCHAR2(128) NOT NULL,
    changed_at TIMESTAMP WITH TIME ZONE NOT NULL
);

CREATE INDEX IF NOT EXISTS ix_col_audit_period ON collection_queue_audit (period);

CREATE TABLE IF NOT EXISTS collection_run_error (
    error_id NUMBER GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    period DATE NOT NULL,
    error_code NUMBER NOT NULL,
    error_message VARCHAR2(1000) NOT NULL,
    logged_at TIMESTAMP WITH TIME ZONE DEFAULT SYSTIMESTAMP NOT NULL
);

COMMENT ON TABLE collection_model IS 'He so logistic tren thang do goc, theo ky huan luyen';
COMMENT ON COLUMN collection_model.training_period IS 'Thang moc cua tap huan luyen';
COMMENT ON COLUMN collection_model.intercept IS 'He so chan';
COMMENT ON COLUMN collection_model.delinquency IS 'He so so thang qua han hien tai';
COMMENT ON COLUMN collection_model.prior_delinquency IS 'He so so thang qua han ky lien truoc';
COMMENT ON COLUMN collection_model.recent_peak IS 'He so muc qua han cao nhat cua ba ky';
COMMENT ON COLUMN collection_model.credit_risk IS 'He so diem tin dung quy doi';
COMMENT ON COLUMN collection_model.leverage IS 'He so ty le vay tren gia tri tai san quy doi';
COMMENT ON COLUMN collection_model.age_years IS 'He so tuoi khoan vay tinh theo nam';
COMMENT ON COLUMN collection_model.modified IS 'He so co tai co cau';
COMMENT ON COLUMN collection_model.missing_prior IS 'He so co thieu qua han ky truoc';

COMMENT ON TABLE collection_score IS 'Diem hanh vi va ket qua quan sat sau sau thang';
COMMENT ON COLUMN collection_score.period IS 'Ky cham diem';
COMMENT ON COLUMN collection_score.loan_id IS 'Khoa khoan vay';
COMMENT ON COLUMN collection_score.pd_6m IS 'Xac suat cham qua han nghiem trong hoac loss trong sau thang';
COMMENT ON COLUMN collection_score.outcome_d90_6m IS 'Co su kien 1, khong thay su kien 0, chua du cua so NULL';
COMMENT ON COLUMN collection_score.training_period IS 'Ky cua mo hinh da ap dung';

COMMENT ON TABLE ref_collection_strategy IS 'Danh muc chien luoc thu no mo phong';
COMMENT ON COLUMN ref_collection_strategy.strategy_code IS 'Ma chien luoc';
COMMENT ON COLUMN ref_collection_strategy.description IS 'Mo ta chien luoc';
COMMENT ON TABLE collection_capacity IS 'Nang luc xu ly theo chien luoc trong moi ky';
COMMENT ON COLUMN collection_capacity.strategy_code IS 'Ma chien luoc';
COMMENT ON COLUMN collection_capacity.capacity IS 'So khoan toi da moi ky';

COMMENT ON TABLE collection_queue IS 'Hang doi thu no theo ky va uu tien';
COMMENT ON COLUMN collection_queue.period IS 'Ky cua hang doi';
COMMENT ON COLUMN collection_queue.loan_id IS 'Khoa khoan vay';
COMMENT ON COLUMN collection_queue.priority_rank IS 'Thu tu uu tien toan hang doi';
COMMENT ON COLUMN collection_queue.strategy_code IS 'Chien luoc duoc gan';
COMMENT ON COLUMN collection_queue.expected_loss IS 'Ton that ky vong mo phong bang USD';
COMMENT ON COLUMN collection_queue.status IS 'Trang thai xu ly';

COMMENT ON TABLE collection_queue_audit IS 'Lich su thay doi trang thai xu ly';
COMMENT ON COLUMN collection_queue_audit.audit_id IS 'Khoa su kien';
COMMENT ON COLUMN collection_queue_audit.period IS 'Ky cua hang doi';
COMMENT ON COLUMN collection_queue_audit.loan_id IS 'Khoa khoan vay tai thoi diem thay doi';
COMMENT ON COLUMN collection_queue_audit.old_status IS 'Trang thai truoc khi doi';
COMMENT ON COLUMN collection_queue_audit.new_status IS 'Trang thai sau khi doi';
COMMENT ON COLUMN collection_queue_audit.changed_by IS 'Tai khoan phien Oracle thuc hien UPDATE';
COMMENT ON COLUMN collection_queue_audit.changed_at IS 'Thoi diem thay doi';

COMMENT ON TABLE collection_run_error IS 'Loi khi lam moi hang doi, luu qua rollback';
COMMENT ON COLUMN collection_run_error.error_id IS 'Khoa nhat ky';
COMMENT ON COLUMN collection_run_error.period IS 'Ky xu ly gap loi';
COMMENT ON COLUMN collection_run_error.error_code IS 'Ma loi Oracle';
COMMENT ON COLUMN collection_run_error.error_message IS 'Thong diep loi';
COMMENT ON COLUMN collection_run_error.logged_at IS 'Thoi diem ghi loi';

BEGIN
    MERGE INTO ref_collection_strategy r
    USING (
        SELECT 'MONITOR' AS code, 'Theo doi khoan rui ro thap' AS description FROM dual
        UNION ALL SELECT 'CONTACT', 'Lien he som' FROM dual
        UNION ALL SELECT 'WORKOUT', 'Ra soat phuong an ho tro' FROM dual
        UNION ALL SELECT 'SPECIALIST', 'Ra soat chuyen sau ve tai san bao dam' FROM dual
    ) s ON (s.code = r.strategy_code)
    WHEN NOT MATCHED THEN INSERT (strategy_code, description) VALUES (s.code, s.description);

    MERGE INTO collection_capacity c
    USING (
        SELECT 'MONITOR' AS code, 1000 AS capacity FROM dual
        UNION ALL SELECT 'CONTACT', 500 FROM dual
        UNION ALL SELECT 'WORKOUT', 250 FROM dual
        UNION ALL SELECT 'SPECIALIST', 100 FROM dual
    ) s ON (s.code = c.strategy_code)
    WHEN NOT MATCHED THEN INSERT (strategy_code, capacity) VALUES (s.code, s.capacity);
END;
/

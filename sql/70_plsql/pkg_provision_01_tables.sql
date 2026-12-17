CREATE TABLE IF NOT EXISTS stress_scenario (
    scenario_code VARCHAR2(7 BYTE) PRIMARY KEY,
    roll_from DATE NOT NULL,
    roll_through DATE NOT NULL,
    description VARCHAR2(200 CHAR) NOT NULL,
    CONSTRAINT ck_stress_code CHECK (scenario_code IN ('BASE', 'ADVERSE', 'SEVERE')),
    CONSTRAINT ck_stress_window CHECK (
        roll_from = TRUNC(roll_from, 'MM') AND roll_through = TRUNC(roll_through, 'MM')
        AND roll_from <= roll_through
    )
);

CREATE TABLE IF NOT EXISTS ecl_loan (
    period DATE NOT NULL,
    scenario_code VARCHAR2(7 BYTE) NOT NULL REFERENCES stress_scenario (scenario_code),
    loan_id NUMBER(10) NOT NULL REFERENCES loan (loan_id),
    stage NUMBER(1) NOT NULL,
    pd_12m NUMBER(15,14) NOT NULL,
    lgd NUMBER(15,14) NOT NULL,
    ead NUMBER(12,2) NOT NULL,
    ecl NUMBER(14,2) NOT NULL,
    CONSTRAINT pk_ecl_loan PRIMARY KEY (period, scenario_code, loan_id),
    CONSTRAINT ck_ecl_period CHECK (period = TRUNC(period, 'MM')),
    CONSTRAINT ck_ecl_stage CHECK (stage IN (1, 2, 3)),
    CONSTRAINT ck_ecl_pd CHECK (pd_12m BETWEEN 0 AND 1),
    CONSTRAINT ck_ecl_lgd CHECK (lgd BETWEEN 0 AND 2),
    CONSTRAINT ck_ecl_ead CHECK (ead > 0),
    CONSTRAINT ck_ecl_amount CHECK (ecl = ROUND(pd_12m * lgd * ead, 2))
) SEGMENT CREATION IMMEDIATE;

CREATE INDEX IF NOT EXISTS ix_ecl_loan_id ON ecl_loan (loan_id);
CREATE INDEX IF NOT EXISTS ix_ecl_scenario ON ecl_loan (scenario_code);

COMMENT ON TABLE stress_scenario IS 'Cửa sổ dữ liệu chuyển nhóm dùng để hiệu chỉnh kịch bản';
COMMENT ON COLUMN stress_scenario.scenario_code IS 'Mã kịch bản BASE, ADVERSE hoặc SEVERE';
COMMENT ON COLUMN stress_scenario.roll_from IS 'Tháng xuất phát đầu tiên của cửa sổ roll rate';
COMMENT ON COLUMN stress_scenario.roll_through IS 'Tháng xuất phát cuối cùng của cửa sổ roll rate';
COMMENT ON COLUMN stress_scenario.description IS 'Mô tả giai đoạn lịch sử';
COMMENT ON TABLE ecl_loan IS 'Dự phòng ECL giản lược theo kỳ, kịch bản và khoản vay';
COMMENT ON COLUMN ecl_loan.period IS 'Ngày đầu tháng báo cáo';
COMMENT ON COLUMN ecl_loan.scenario_code IS 'Kịch bản dùng tính PD 12 tháng';
COMMENT ON COLUMN ecl_loan.loan_id IS 'Khóa khoản vay';
COMMENT ON COLUMN ecl_loan.stage IS 'Stage xác định theo số tháng quá hạn';
COMMENT ON COLUMN ecl_loan.pd_12m IS 'Xác suất chạm vỡ nợ trong 12 tháng';
COMMENT ON COLUMN ecl_loan.lgd IS 'Tỷ lệ tổn thất trên dư nợ khi kết thúc theo lứa hoặc danh mục';
COMMENT ON COLUMN ecl_loan.ead IS 'Dư nợ gốc của khoản vay tại kỳ theo USD';
COMMENT ON COLUMN ecl_loan.ecl IS 'PD nhân LGD nhân EAD, làm tròn đến cent USD';

MERGE INTO stress_scenario target
USING (
    SELECT 'BASE' AS scenario_code, DATE '2013-01-01' AS roll_from,
           DATE '2019-12-01' AS roll_through, 'Giai đoạn sau khủng hoảng 2013–2019' AS description
    FROM dual
    UNION ALL SELECT 'ADVERSE', DATE '2008-01-01', DATE '2008-12-01', 'Khủng hoảng nhà ở năm 2008' FROM dual
    UNION ALL SELECT 'SEVERE', DATE '2009-01-01', DATE '2009-12-01', 'Khủng hoảng nhà ở năm 2009' FROM dual
) source ON (target.scenario_code = source.scenario_code)
WHEN NOT MATCHED THEN INSERT (scenario_code, roll_from, roll_through, description)
VALUES (source.scenario_code, source.roll_from, source.roll_through, source.description);

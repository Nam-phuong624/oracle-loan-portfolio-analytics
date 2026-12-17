CREATE OR REPLACE TRIGGER trg_collection_queue_status
AFTER UPDATE OF status ON collection_queue
FOR EACH ROW
WHEN (OLD.status <> NEW.status)
BEGIN
    INSERT INTO collection_queue_audit (period, loan_id, old_status, new_status, changed_by, changed_at)
    VALUES (:NEW.period, :NEW.loan_id, :OLD.status, :NEW.status,
            SYS_CONTEXT('USERENV', 'SESSION_USER'), SYSTIMESTAMP);
END;
/

DECLARE
    l_exists NUMBER;
BEGIN
    SELECT COUNT(*) INTO l_exists FROM user_scheduler_jobs WHERE job_name = 'JOB_COLLECTIONS_MONTHLY';
    IF l_exists = 0 THEN
        DBMS_SCHEDULER.CREATE_JOB(
            job_name        => 'JOB_COLLECTIONS_MONTHLY',
            job_type        => 'STORED_PROCEDURE',
            job_action      => 'PKG_COLLECTIONS.RUN_MONTHLY',
            start_date      => SYSTIMESTAMP,
            repeat_interval => 'FREQ=MONTHLY;BYMONTHDAY=5;BYHOUR=2;BYMINUTE=0;BYSECOND=0',
            enabled         => FALSE,
            auto_drop       => FALSE
        );
    END IF;
END;
/

-- Chạy trên PDB bằng tài khoản quản trị.
DECLARE
    l_tablespace DBA_USERS.DEFAULT_TABLESPACE%TYPE;
BEGIN
    EXECUTE IMMEDIATE 'CREATE USER IF NOT EXISTS CREDIT_APP IDENTIFIED BY '
        || DBMS_ASSERT.ENQUOTE_NAME('"' || :app_password || '"', FALSE);

    SELECT default_tablespace
      INTO l_tablespace
      FROM dba_users
     WHERE username = 'CREDIT_APP';

    EXECUTE IMMEDIATE 'ALTER USER CREDIT_APP QUOTA 10G ON '
        || DBMS_ASSERT.ENQUOTE_NAME(l_tablespace, FALSE);
END;
/

GRANT CREATE SESSION, CREATE TABLE, CREATE VIEW, CREATE PROCEDURE,
      CREATE SEQUENCE, CREATE TRIGGER, CREATE MATERIALIZED VIEW,
      CREATE JOB, CREATE TYPE TO CREDIT_APP;

-- Cấp trực tiếp từng quyền còn thiếu bằng tài khoản có quyền trên các view SYS.
BEGIN
    FOR plan_view IN (
        SELECT COLUMN_VALUE AS view_name
          FROM TABLE(SYS.ODCIVARCHAR2LIST(
              'V_$SQL', 'V_$SQL_PLAN', 'V_$SQL_PLAN_STATISTICS_ALL', 'V_$SESSION'
          ))
        MINUS
        SELECT table_name
          FROM dba_tab_privs
         WHERE owner = 'SYS' AND grantee = 'CREDIT_APP' AND privilege = 'SELECT'
    ) LOOP
        EXECUTE IMMEDIATE 'GRANT SELECT ON SYS.'
            || DBMS_ASSERT.SIMPLE_SQL_NAME(plan_view.view_name) || ' TO CREDIT_APP';
    END LOOP;
END;
/

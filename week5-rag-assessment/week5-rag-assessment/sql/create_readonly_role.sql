-- Postgres equivalent of the read-only SQLite connection.
-- Run with: psql -v pw='...' -f sql/create_readonly_role.sql   (never commit the password)
CREATE ROLE hr_readonly LOGIN PASSWORD :'pw';
GRANT CONNECT ON DATABASE hr TO hr_readonly;
GRANT USAGE ON SCHEMA public TO hr_readonly;
GRANT SELECT ON employees, leave_balances TO hr_readonly;
-- No INSERT/UPDATE/DELETE/DROP/ALTER granted: writes and DDL are refused by the database itself.

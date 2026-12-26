-- Disposable PostgreSQL only. Never point at production.
create schema extensions;
create extension pgcrypto with schema extensions;
create schema vault;
create table vault.decrypted_secrets(name text primary key,decrypted_secret text not null);
create function vault.create_secret(secret text,secret_name text,description text) returns void language sql as $$ insert into vault.decrypted_secrets values(secret_name,secret) $$;
create schema nn_recovery;
revoke all on schema nn_recovery from public,anon,authenticated,service_role;
\ir nn_monthly_recovery.sql
do $$
declare stamp timestamptz;
begin
 stamp:=nn_recovery.capture_monthly();
 if nn_recovery.drill_monthly(stamp)<>2 then raise exception 'Restore count mismatch'; end if;
 if (select count(*) from nn_analytics_private.monthly_totals)<>2 then raise exception 'Archive changed'; end if;
 if has_table_privilege('service_role','nn_recovery.monthly_snapshots','SELECT') or has_function_privilege('anon','nn_recovery.capture_monthly()','EXECUTE') then raise exception 'Unexpected recovery access'; end if;
end $$;

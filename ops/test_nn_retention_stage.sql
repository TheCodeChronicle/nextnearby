-- Run only in a fresh isolated database with roles anon/authenticated/service_role.
-- psql -v ON_ERROR_STOP=1 -f ops/test_nn_retention_stage.sql
create table public.nn_traffic_hourly(hour timestamptz,event text,total bigint);
insert into public.nn_traffic_hourly values
(date_trunc('month',now(),'UTC')-interval '2 days','view',3),
(date_trunc('month',now(),'UTC')-interval '1 day','view',4),
(date_trunc('month',now(),'UTC')-interval '1 day','leave',2),
(now(),'view',9);
\ir nn_retention_preview.sql
\ir nn_monthly_archive_stage.sql
do $$
begin
 if nn_analytics_private.stage_monthly_totals()<>2 then raise exception 'First staging failed'; end if;
 if nn_analytics_private.stage_monthly_totals()<>0 then raise exception 'Duplicate staging'; end if;
 if (select sum(total) from nn_analytics_private.monthly_totals)<>9 then raise exception 'Totals mismatch'; end if;
 if (select count(*) from public.nn_traffic_hourly)<>4 then raise exception 'Source changed'; end if;
 if (select count(*) from nn_analytics_private.monthly_totals)<>2 then raise exception 'Unexpected archive dimensions'; end if;
 if has_table_privilege('anon','nn_analytics_private.monthly_totals','SELECT') or has_table_privilege('authenticated','nn_analytics_private.monthly_totals','SELECT') or has_table_privilege('service_role','nn_analytics_private.monthly_totals','SELECT') then raise exception 'Unexpected access'; end if;
 if has_function_privilege('service_role','nn_analytics_private.stage_monthly_totals()','EXECUTE') then raise exception 'Unexpected execute access'; end if;
end $$;

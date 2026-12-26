-- Run after isolated staging and recovery acceptance fixtures.
\ir nn_monthly_automation.sql
do $$
declare r jsonb;
begin
 for i in 1..16 loop r:=nn_analytics_private.refresh_monthly_archive(); end loop;
 if (r->>'restored')::integer<>2 or (r->>'changed')::integer<>0 then raise exception 'Refresh mismatch'; end if;
 if (select count(*) from nn_recovery.monthly_snapshots)<>14 then raise exception 'Snapshot retention mismatch'; end if;
 if (select sum(total) from nn_analytics_private.monthly_totals)<>9 then raise exception 'Totals changed'; end if;
 if (select count(*) from public.nn_traffic_hourly)<>4 then raise exception 'Hourly source changed'; end if;
 if has_function_privilege('service_role','nn_analytics_private.refresh_monthly_archive()','EXECUTE') then raise exception 'Unexpected access'; end if;
end $$;

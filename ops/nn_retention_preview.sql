-- Read-only retention preview; no production rows changed.
-- UTC calendar months, completed months only, no page or visitor dimensions.
begin;
create schema if not exists nn_analytics_private;
create function nn_analytics_private.retention_preview()
returns table(month_start date, event_type text, total numeric)
language sql stable security invoker set search_path=pg_catalog set timezone='UTC' as $$
 select date_trunc('month', hour)::date, event, sum(total)
 from public.nn_traffic_hourly
 where hour < date_trunc('month', now())
 group by 1,2 order by 1,2
$$;
revoke all on function nn_analytics_private.retention_preview() from public,anon,authenticated,service_role;
commit;

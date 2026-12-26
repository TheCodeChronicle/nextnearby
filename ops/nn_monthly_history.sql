-- Read-only aggregate projection; no direct archive grants and no deletion.
create function public.nn_monthly_history()
returns table(month_start date,event_type text,total numeric)
language sql stable security definer set search_path=pg_catalog set timezone='UTC' as $$
 select m.month_start,m.event_type,m.total
 from nn_analytics_private.monthly_totals m
 where m.month_start >= (date_trunc('month',now())-interval '36 months')::date
 and m.month_start < date_trunc('month',now())::date
 and m.event_type in ('view','entry','internal','outbound','leave')
 order by m.month_start desc,m.event_type
$$;
revoke all on function public.nn_monthly_history() from public,anon,authenticated,service_role;
grant execute on function public.nn_monthly_history() to service_role;

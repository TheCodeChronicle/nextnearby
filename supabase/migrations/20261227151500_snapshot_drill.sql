create table nn_recovery.last_check (
 singleton boolean primary key check(singleton), checked_at timestamptz not null,
 daily_at timestamptz not null, monthly_at timestamptz not null
);
alter table nn_recovery.last_check enable row level security;
revoke all on nn_recovery.last_check from public,anon,authenticated,service_role;

create function nn_recovery.check_latest() returns void language plpgsql
set search_path=pg_catalog set timezone='UTC' as $$
declare d timestamptz; m timestamptz; result jsonb;
begin
 select max(captured) into d from nn_recovery.snapshots_v2;
 select max(captured) into m from nn_recovery.monthly_snapshots;
 if d is null or m is null or least(d,m)<now()-interval '26 hours' then raise exception 'Missing recent snapshot'; end if;
 result:=nn_recovery.drill_v2(d);
 if jsonb_typeof(result) is distinct from 'object' or not (result ?& array['nn_owner_vault','nn_google_token','nn_traffic_hourly']) then raise exception 'Incomplete coverage'; end if;
 if nn_recovery.drill_monthly(m) is null then raise exception 'Monthly verification failed'; end if;
 insert into nn_recovery.last_check values(true,clock_timestamp(),d,m)
 on conflict(singleton) do update set checked_at=excluded.checked_at,daily_at=excluded.daily_at,monthly_at=excluded.monthly_at;
end $$;
revoke all on function nn_recovery.check_latest() from public,anon,authenticated,service_role;

create function public.nn_snapshot_status() returns table(daily timestamptz,monthly timestamptz,verified timestamptz,active boolean)
language sql stable security definer set search_path=pg_catalog as $$
 with latest as (select (select max(captured) from nn_recovery.snapshots_v2) d,
 (select max(captured) from nn_recovery.monthly_snapshots) m)
 select d,m,c.checked_at,(select count(*)=3 from cron.job where active and jobname in ('nn-encrypted-snapshot-v2','nn-monthly-archive-v1','nn-check-latest-snapshots'))
 from latest left join nn_recovery.last_check c on c.daily_at=d and c.monthly_at=m
$$;
revoke all on function public.nn_snapshot_status() from public,anon,authenticated;
grant execute on function public.nn_snapshot_status() to service_role;
select cron.schedule('nn-check-latest-snapshots','12 9 * * *','set statement_timeout = ''60s''; select nn_recovery.check_latest();');

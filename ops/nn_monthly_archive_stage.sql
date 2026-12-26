-- Staging only: administrator-owned monthly archive, no deletion or schedule.
-- Apply after nn_retention_preview.sql. Existing hourly rows are untouched.
begin;
create table nn_analytics_private.monthly_totals (
 month_start date not null check(extract(day from month_start)=1),
 event_type text not null,
 total numeric not null check(total>=0),
 primary key(month_start,event_type)
);
alter table nn_analytics_private.monthly_totals enable row level security;
revoke all on nn_analytics_private.monthly_totals from public,anon,authenticated,service_role;
-- Preview and archive intentionally share UTC boundaries. Replacement rather than
-- increment makes repeat staging runs idempotent while hourly sources remain intact.
create function nn_analytics_private.stage_monthly_totals()
returns bigint language plpgsql security invoker set search_path=pg_catalog set timezone='UTC' as $$
declare affected bigint;
begin
 perform pg_advisory_xact_lock(77603109);
 insert into nn_analytics_private.monthly_totals(month_start,event_type,total)
 select p.month_start,p.event_type,p.total from nn_analytics_private.retention_preview() p
 on conflict(month_start,event_type) do update set total=excluded.total
 where monthly_totals.total is distinct from excluded.total;
 get diagnostics affected=row_count;
 return affected;
end $$;
revoke all on function nn_analytics_private.stage_monthly_totals() from public,anon,authenticated,service_role;
commit;

-- Read-only inventory. Run in an authorized private SQL session.
-- Coverage refers only to the five-table nn_recovery_v1 logical snapshot.
begin read only;
select n.nspname as schema, c.relname as table_name, greatest(c.reltuples,0)::bigint as estimated_rows,
 case when n.nspname='public' and c.relname in
  ('nn_community_tips','nn_google_token','nn_owner_vault','nn_seo_monitor','nn_traffic_hourly')
  then 'included in v1 snapshot'
 when (n.nspname='public' and c.relname in ('nn_owner_sessions','nn_owner_session_control'))
   or (n.nspname='nn_analytics_private' and c.relname='event_keys')
  then 'ephemeral - intentionally excluded'
 when n.nspname='nn_recovery' then 'backup infrastructure - separate custody required'
 else 'NOT IN V1 SNAPSHOT - review recovery requirements' end as coverage
from pg_class c join pg_namespace n on n.oid=c.relnamespace
where c.relkind in ('r','p') and n.nspname not in ('pg_catalog','information_schema','extensions','vault','cron','net')
 and n.nspname not like 'pg\_%'
order by coverage, 1, 2;
commit;

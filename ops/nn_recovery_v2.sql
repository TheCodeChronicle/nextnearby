-- Expanded recovery, separate from v1. No application rows modified.
-- Install as postgres in one transaction. Keep historical v1 snapshots.
create table nn_recovery.snapshots_v2 (
 captured timestamptz primary key default clock_timestamp(),
 ciphertext bytea not null check(octet_length(ciphertext) between 1 and 4194304)
);
alter table nn_recovery.snapshots_v2 enable row level security;
revoke all on nn_recovery.snapshots_v2 from public, anon, authenticated, service_role;
select vault.create_secret(encode(extensions.gen_random_bytes(32),'hex'),'nn_recovery_v2','NextNearby expanded logical snapshots');
create function nn_recovery.drill_v2(point_in_time timestamptz)
returns jsonb language plpgsql security invoker set search_path=pg_catalog set timezone='UTC' as $$
declare payload jsonb; tab text; restored jsonb; counts jsonb:='{}';
begin
 select extensions.pgp_sym_decrypt(s.ciphertext,k.decrypted_secret)::jsonb into strict payload
 from nn_recovery.snapshots_v2 s cross join vault.decrypted_secrets k
 where s.captured=point_in_time and k.name='nn_recovery_v2';
 if jsonb_typeof(payload)<>'object' or (select count(*) from jsonb_object_keys(payload))<>12 then raise exception 'Unexpected snapshot scope'; end if;
 foreach tab in array array['nn_community_tips','nn_google_token','nn_owner_vault','nn_seo_monitor','nn_traffic_hourly','nn_development_candidates','nn_development_review_events','nn_municipal_alert_review_events','nn_municipal_change_alerts','nn_municipal_schedule_runs','nn_municipal_sync_runs','nn_performance_checks'] loop
  if jsonb_typeof(payload->tab) is distinct from 'array' then raise exception 'Invalid table'; end if;
  execute format('create temporary table %I (like public.%I including all) on commit drop',tab,tab);
  execute format('insert into pg_temp.%I select * from jsonb_populate_recordset(null::public.%I,$1)',tab,tab) using payload->tab;
  execute format('select coalesce(jsonb_agg(to_jsonb(t) order by to_jsonb(t)),''[]'') from pg_temp.%I t',tab) into restored;
  if restored is distinct from payload->tab then raise exception 'Restore mismatch'; end if;
  counts:=counts||jsonb_build_object(tab,jsonb_array_length(restored));
  execute format('drop table pg_temp.%I',tab);
 end loop;
 return counts;
exception when others then raise exception 'Expanded restore failed on % (%)',tab,sqlstate;
end $$;
create function nn_recovery.capture_v2() returns timestamptz
language plpgsql security invoker set search_path=pg_catalog set timezone='UTC' as $$
declare stamp timestamptz;
begin
 perform pg_advisory_xact_lock(77603108);
 insert into nn_recovery.snapshots_v2(ciphertext)
 select extensions.pgp_sym_encrypt(jsonb_build_object(
 'nn_community_tips',(select coalesce(jsonb_agg(to_jsonb(t) order by to_jsonb(t)),'[]') from public.nn_community_tips t),
 'nn_google_token',(select coalesce(jsonb_agg(to_jsonb(t) order by to_jsonb(t)),'[]') from public.nn_google_token t),
 'nn_owner_vault',(select coalesce(jsonb_agg(to_jsonb(t) order by to_jsonb(t)),'[]') from public.nn_owner_vault t),
 'nn_seo_monitor',(select coalesce(jsonb_agg(to_jsonb(t) order by to_jsonb(t)),'[]') from public.nn_seo_monitor t),
 'nn_traffic_hourly',(select coalesce(jsonb_agg(to_jsonb(t) order by to_jsonb(t)),'[]') from public.nn_traffic_hourly t),
 'nn_development_candidates',(select coalesce(jsonb_agg(to_jsonb(t) order by to_jsonb(t)),'[]') from public.nn_development_candidates t),
 'nn_development_review_events',(select coalesce(jsonb_agg(to_jsonb(t) order by to_jsonb(t)),'[]') from public.nn_development_review_events t),
 'nn_municipal_alert_review_events',(select coalesce(jsonb_agg(to_jsonb(t) order by to_jsonb(t)),'[]') from public.nn_municipal_alert_review_events t),
 'nn_municipal_change_alerts',(select coalesce(jsonb_agg(to_jsonb(t) order by to_jsonb(t)),'[]') from public.nn_municipal_change_alerts t),
 'nn_municipal_schedule_runs',(select coalesce(jsonb_agg(to_jsonb(t) order by to_jsonb(t)),'[]') from public.nn_municipal_schedule_runs t),
 'nn_municipal_sync_runs',(select coalesce(jsonb_agg(to_jsonb(t) order by to_jsonb(t)),'[]') from public.nn_municipal_sync_runs t),
 'nn_performance_checks',(select coalesce(jsonb_agg(to_jsonb(t) order by to_jsonb(t)),'[]') from public.nn_performance_checks t)
 )::text,k.decrypted_secret,'cipher-algo=aes256,compress-algo=1')
 from vault.decrypted_secrets k where k.name='nn_recovery_v2' returning captured into strict stamp;
 perform nn_recovery.drill_v2(stamp);
 delete from nn_recovery.snapshots_v2 where captured in (select captured from nn_recovery.snapshots_v2 order by captured desc offset 14);
 return stamp;
end $$;
revoke all on function nn_recovery.capture_v2(),nn_recovery.drill_v2(timestamptz) from public,anon,authenticated,service_role;
select nn_recovery.capture_v2();
select cron.schedule('nn-encrypted-snapshot-v2','47 8 * * *','select nn_recovery.capture_v2()');

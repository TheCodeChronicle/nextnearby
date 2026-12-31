-- Keep the original Vault key, retention, roles and schedule. Older snapshots remain readable.
CREATE OR REPLACE FUNCTION nn_recovery.drill_v2(point_in_time timestamp with time zone)
 RETURNS jsonb
 LANGUAGE plpgsql
 SET search_path TO 'pg_catalog'
 SET "TimeZone" TO 'UTC'
AS $function$
declare payload jsonb; tab text; restored jsonb; counts jsonb:='{}'; tables text[];
begin
 select extensions.pgp_sym_decrypt(s.ciphertext,k.decrypted_secret)::jsonb into strict payload
 from nn_recovery.snapshots_v2 s cross join vault.decrypted_secrets k
 where s.captured=point_in_time and k.name='nn_recovery_v2';
 tables:=array['nn_community_tips','nn_google_token','nn_owner_vault','nn_seo_monitor','nn_traffic_hourly','nn_development_candidates','nn_development_review_events','nn_municipal_alert_review_events','nn_municipal_change_alerts','nn_municipal_schedule_runs','nn_municipal_sync_runs','nn_performance_checks'];
 if payload ? 'nn_seo_daily' then tables:=array_append(tables,'nn_seo_daily'); end if;
 if payload ?| array['nn_autocare','nn_autocare_log','nn_seo_daily_domain','nn_seo_daily_prefix'] then
  tables:=tables||array['nn_autocare','nn_autocare_log','nn_seo_daily_domain','nn_seo_daily_prefix'];
 end if;
 if jsonb_typeof(payload) is distinct from 'object' or (select count(*) from jsonb_object_keys(payload))<>cardinality(tables) then raise exception 'Unexpected snapshot scope'; end if;
 foreach tab in array tables loop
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
end $function$
;
CREATE OR REPLACE FUNCTION nn_recovery.capture_v2()
 RETURNS timestamp with time zone
 LANGUAGE plpgsql
 SET search_path TO 'pg_catalog'
 SET "TimeZone" TO 'UTC'
AS $function$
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
 'nn_performance_checks',(select coalesce(jsonb_agg(to_jsonb(t) order by to_jsonb(t)),'[]') from public.nn_performance_checks t),
 'nn_seo_daily',(select coalesce(jsonb_agg(to_jsonb(t) order by to_jsonb(t)),'[]') from public.nn_seo_daily t),
 'nn_autocare',(select coalesce(jsonb_agg(to_jsonb(t) order by to_jsonb(t)),'[]') from public.nn_autocare t),
 'nn_autocare_log',(select coalesce(jsonb_agg(to_jsonb(t) order by to_jsonb(t)),'[]') from public.nn_autocare_log t),
 'nn_seo_daily_domain',(select coalesce(jsonb_agg(to_jsonb(t) order by to_jsonb(t)),'[]') from public.nn_seo_daily_domain t),
 'nn_seo_daily_prefix',(select coalesce(jsonb_agg(to_jsonb(t) order by to_jsonb(t)),'[]') from public.nn_seo_daily_prefix t)
 )::text,k.decrypted_secret,'cipher-algo=aes256,compress-algo=1')
 from vault.decrypted_secrets k where k.name='nn_recovery_v2' returning captured into strict stamp;
 if not (nn_recovery.drill_v2(stamp) ?& array['nn_seo_daily','nn_autocare','nn_autocare_log','nn_seo_daily_domain','nn_seo_daily_prefix']) then raise exception 'Incomplete recovery snapshot'; end if;
 delete from nn_recovery.snapshots_v2 where captured in (select captured from nn_recovery.snapshots_v2 order by captured desc offset 14);
 return stamp;
end $function$
;
CREATE OR REPLACE FUNCTION nn_recovery.check_latest()
 RETURNS void
 LANGUAGE plpgsql
 SET search_path TO 'pg_catalog'
 SET "TimeZone" TO 'UTC'
AS $function$
declare d timestamptz; m timestamptz; result jsonb;
begin
 select max(captured) into d from nn_recovery.snapshots_v2;
 select max(captured) into m from nn_recovery.monthly_snapshots;
 if d is null or m is null or least(d,m)<now()-interval '26 hours' then raise exception 'Missing recent snapshot'; end if;
 result:=nn_recovery.drill_v2(d);
 if jsonb_typeof(result) is distinct from 'object' or not (result ?& array['nn_owner_vault','nn_google_token','nn_traffic_hourly','nn_seo_daily','nn_autocare','nn_autocare_log','nn_seo_daily_domain','nn_seo_daily_prefix']) then raise exception 'Incomplete coverage'; end if;
 if nn_recovery.drill_monthly(m) is null then raise exception 'Monthly verification failed'; end if;
 insert into nn_recovery.last_check values(true,clock_timestamp(),d,m)
 on conflict(singleton) do update set checked_at=excluded.checked_at,daily_at=excluded.daily_at,monthly_at=excluded.monthly_at;
end $function$
;
do $verify$
declare previous_stamp timestamptz;
begin
 perform pg_advisory_xact_lock(77603108);
 select max(captured) into previous_stamp from nn_recovery.snapshots_v2;
 if previous_stamp is not null then perform nn_recovery.drill_v2(previous_stamp); end if;
 if (select count(*) from nn_recovery.snapshots_v2)<14 then
  perform nn_recovery.capture_v2();
  perform nn_recovery.check_latest();
 end if;
end $verify$;

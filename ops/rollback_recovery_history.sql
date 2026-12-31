-- Restore the earlier capture and verification scope only. Keep the expanded reader and all existing snapshots.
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
 'nn_seo_daily',(select coalesce(jsonb_agg(to_jsonb(t) order by to_jsonb(t)),'[]') from public.nn_seo_daily t)
 )::text,k.decrypted_secret,'cipher-algo=aes256,compress-algo=1')
 from vault.decrypted_secrets k where k.name='nn_recovery_v2' returning captured into strict stamp;
 if not (nn_recovery.drill_v2(stamp) ? 'nn_seo_daily') then raise exception 'Missing SEO history'; end if;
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
 if jsonb_typeof(result) is distinct from 'object' or not (result ?& array['nn_owner_vault','nn_google_token','nn_traffic_hourly','nn_seo_daily']) then raise exception 'Incomplete coverage'; end if;
 if nn_recovery.drill_monthly(m) is null then raise exception 'Monthly verification failed'; end if;
 insert into nn_recovery.last_check values(true,clock_timestamp(),d,m)
 on conflict(singleton) do update set checked_at=excluded.checked_at,daily_at=excluded.daily_at,monthly_at=excluded.monthly_at;
end $function$
;

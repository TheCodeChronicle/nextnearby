-- Apply once as postgres. Run in one transaction.
create extension if not exists pg_cron;
create schema nn_recovery;
revoke all on schema nn_recovery from public, anon, authenticated, service_role;
create table nn_recovery.snapshots (
  captured timestamptz primary key default clock_timestamp(),
  ciphertext bytea not null check(octet_length(ciphertext) between 1 and 4194304)
);
alter table nn_recovery.snapshots enable row level security;
revoke all on nn_recovery.snapshots from public, anon, authenticated, service_role;
do $$ begin
  perform vault.create_secret(encode(extensions.gen_random_bytes(32),'hex'),'nn_recovery_v1','NextNearby logical snapshots v1');
end $$;

create function nn_recovery.drill(point_in_time timestamptz)
returns jsonb language plpgsql security invoker set search_path=pg_catalog set timezone='UTC' as $$
declare
  payload jsonb;
  tab text;
  restored jsonb;
  counts jsonb := '{}';
begin
  select extensions.pgp_sym_decrypt(s.ciphertext,k.decrypted_secret)::jsonb into strict payload
  from nn_recovery.snapshots s cross join vault.decrypted_secrets k
  where s.captured=point_in_time and k.name='nn_recovery_v1';
  foreach tab in array array['nn_community_tips','nn_google_token','nn_owner_vault','nn_seo_monitor','nn_traffic_hourly'] loop
    execute format('create temporary table %I (like public.%I including all) on commit drop',tab,tab);
    execute format('insert into pg_temp.%I select * from jsonb_populate_recordset(null::public.%I,$1)',tab,tab) using payload->tab;
    execute format('select coalesce(jsonb_agg(to_jsonb(t) order by to_jsonb(t)),''[]'') from pg_temp.%I t',tab) into restored;
    if restored is distinct from payload->tab then raise exception 'Restore mismatch on %',tab; end if;
    counts := counts || jsonb_build_object(tab,jsonb_array_length(restored));
    execute format('drop table pg_temp.%I',tab);
  end loop;
  return counts;
exception when others then raise exception 'Isolated restore failed on % (%)',tab,sqlstate;
end $$;

create function nn_recovery.capture() returns timestamptz
language plpgsql security invoker set search_path=pg_catalog set timezone='UTC' as $$
declare stamp timestamptz;
begin
  perform pg_advisory_xact_lock(77603107);
  insert into nn_recovery.snapshots(ciphertext)
  select extensions.pgp_sym_encrypt(jsonb_build_object(
    'nn_community_tips',(select coalesce(jsonb_agg(to_jsonb(t) order by to_jsonb(t)),'[]') from public.nn_community_tips t),
    'nn_google_token',(select coalesce(jsonb_agg(to_jsonb(t) order by to_jsonb(t)),'[]') from public.nn_google_token t),
    'nn_owner_vault',(select coalesce(jsonb_agg(to_jsonb(t) order by to_jsonb(t)),'[]') from public.nn_owner_vault t),
    'nn_seo_monitor',(select coalesce(jsonb_agg(to_jsonb(t) order by to_jsonb(t)),'[]') from public.nn_seo_monitor t),
    'nn_traffic_hourly',(select coalesce(jsonb_agg(to_jsonb(t) order by to_jsonb(t)),'[]') from public.nn_traffic_hourly t)
  )::text,k.decrypted_secret,'cipher-algo=aes256,compress-algo=1')
  from vault.decrypted_secrets k where k.name='nn_recovery_v1'
  returning captured into strict stamp;
  perform nn_recovery.drill(stamp);
  delete from nn_recovery.snapshots where captured in
    (select captured from nn_recovery.snapshots order by captured desc offset 14);
  return stamp;
end $$;
revoke all on all functions in schema nn_recovery from public, anon, authenticated, service_role;
select nn_recovery.capture();
select cron.schedule('nn-encrypted-snapshot-v1','37 8 * * *','select nn_recovery.capture()');

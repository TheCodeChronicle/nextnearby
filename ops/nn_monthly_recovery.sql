-- Separate encrypted monthly archive recovery, independent of the v1/v2 formats.
-- Requires monthly archive staging and existing nn_recovery schema.
begin;
create table nn_recovery.monthly_snapshots (
 captured timestamptz primary key default clock_timestamp(),
 ciphertext bytea not null check(octet_length(ciphertext) between 1 and 4194304)
);
alter table nn_recovery.monthly_snapshots enable row level security;
revoke all on nn_recovery.monthly_snapshots from public,anon,authenticated,service_role;
select vault.create_secret(encode(extensions.gen_random_bytes(32),'hex'),'nn_monthly_recovery_v1','Monthly analytics archive recovery');
create function nn_recovery.drill_monthly(point_in_time timestamptz)
returns bigint language plpgsql security invoker set search_path=pg_catalog set timezone='UTC' as $$
declare payload jsonb; restored jsonb; n bigint;
begin
 select extensions.pgp_sym_decrypt(s.ciphertext,k.decrypted_secret)::jsonb into strict payload
 from nn_recovery.monthly_snapshots s cross join vault.decrypted_secrets k
 where s.captured=point_in_time and k.name='nn_monthly_recovery_v1';
 if jsonb_typeof(payload) is distinct from 'array' then raise exception 'Invalid monthly snapshot'; end if;
 create temporary table nn_monthly_restore_fixture (like nn_analytics_private.monthly_totals including all) on commit drop;
 insert into pg_temp.nn_monthly_restore_fixture select * from jsonb_populate_recordset(null::nn_analytics_private.monthly_totals,payload);
 select coalesce(jsonb_agg(to_jsonb(t) order by to_jsonb(t)),'[]'),count(*) into restored,n from pg_temp.nn_monthly_restore_fixture t;
 if restored is distinct from payload then raise exception 'Monthly restore mismatch'; end if;
 drop table pg_temp.nn_monthly_restore_fixture;
 return n;
exception when others then raise exception 'Monthly restore failed (%)',sqlstate;
end $$;
create function nn_recovery.capture_monthly() returns timestamptz
language plpgsql security invoker set search_path=pg_catalog set timezone='UTC' as $$
declare stamp timestamptz;
begin
 perform pg_advisory_xact_lock(77603109);
 insert into nn_recovery.monthly_snapshots(ciphertext)
 select extensions.pgp_sym_encrypt((select coalesce(jsonb_agg(to_jsonb(t) order by to_jsonb(t)),'[]') from nn_analytics_private.monthly_totals t)::text,k.decrypted_secret,'cipher-algo=aes256,compress-algo=1')
 from vault.decrypted_secrets k where k.name='nn_monthly_recovery_v1' returning captured into strict stamp;
 perform nn_recovery.drill_monthly(stamp);
 return stamp;
end $$;
revoke all on function nn_recovery.capture_monthly(),nn_recovery.drill_monthly(timestamptz) from public,anon,authenticated,service_role;
commit;

create or replace function public.nn_tip_guard() returns trigger language plpgsql security invoker set search_path = '' as $$
begin
 perform pg_catalog.pg_advisory_xact_lock(715230612);
 if exists(select 1 from public.nn_community_tips where fingerprint=new.fingerprint) then return null; end if;
 if (select count(*) from public.nn_community_tips where created_at >= pg_catalog.now()-interval '24 hours') >= 200 then
 raise exception 'community submission capacity reached' using errcode='P0001';
 end if;
 if (select count(*) from public.nn_community_tips where status='pending') >= 1000 then
 raise exception 'community submission capacity reached' using errcode='P0001';
 end if;
 return new;
end $$;
revoke all on function public.nn_tip_guard() from public,anon,authenticated;
grant execute on function public.nn_tip_guard() to service_role;
create trigger nn_tip_guard_before_insert before insert on public.nn_community_tips for each row execute function public.nn_tip_guard();
create index if not exists nn_community_tips_created_idx on public.nn_community_tips(created_at);
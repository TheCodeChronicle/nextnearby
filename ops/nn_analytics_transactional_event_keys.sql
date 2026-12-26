-- Applied production migration nn_analytics_transactional_event_keys.
create schema if not exists nn_analytics_private;
revoke all on schema nn_analytics_private from public, anon, authenticated;
grant usage on schema nn_analytics_private to service_role;
create table nn_analytics_private.event_keys (event_key uuid primary key, expires_at timestamptz not null default (now()+interval '15 minutes'));
alter table nn_analytics_private.event_keys enable row level security;
revoke all on nn_analytics_private.event_keys from public, anon, authenticated;
grant select,insert on nn_analytics_private.event_keys to service_role;
create index event_keys_expiry on nn_analytics_private.event_keys(expires_at);
create function public.nn_increment_traffic_once(p_key uuid,p_hour timestamptz,p_event text,p_page text,p_via text,p_screen text,p_item text,p_country text) returns boolean language plpgsql security invoker set search_path='' as $$
begin
 insert into nn_analytics_private.event_keys(event_key) values(p_key) on conflict do nothing;
 if not found then return false; end if;
 perform public.nn_increment_traffic(p_hour,p_event,p_page,p_via,p_screen,p_item,p_country);
 return true;
end $$;
revoke all on function public.nn_increment_traffic_once(uuid,timestamptz,text,text,text,text,text,text) from public,anon,authenticated;
grant execute on function public.nn_increment_traffic_once(uuid,timestamptz,text,text,text,text,text,text) to service_role;
select cron.schedule('nn-event-key-expiry','*/5 * * * *','delete from nn_analytics_private.event_keys where expires_at <= now()');

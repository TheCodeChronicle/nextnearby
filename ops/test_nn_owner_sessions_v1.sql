-- ISOLATED DATABASE ONLY. Requires the migration, Supabase roles and pg_cron.
-- Never run against a production project. The test refuses a nonempty store,
-- uses synthetic sealed strings, and rolls back all test rows and state.
begin;
do $$
begin
 if exists(select 1 from public.nn_owner_sessions) then raise exception 'Expected empty isolated store'; end if;
 if not exists(select 1 from public.nn_owner_session_control where singleton and generation=0 and blocked_until is null)
 then raise exception 'Expected fresh isolated control row'; end if;
 if not exists(select 1 from cron.job where jobname='nn-owner-session-expiry-v1' and active)
 then raise exception 'Missing scheduled expiry'; end if;
 if has_table_privilege('anon','public.nn_owner_sessions','SELECT,INSERT,UPDATE,DELETE')
 or has_table_privilege('authenticated','public.nn_owner_sessions','SELECT,INSERT,UPDATE,DELETE')
 or has_table_privilege('anon','public.nn_owner_session_control','SELECT,UPDATE')
 or has_table_privilege('authenticated','public.nn_owner_session_control','SELECT,UPDATE')
 then raise exception 'Unexpected table privilege'; end if;
 if exists(select 1 from pg_proc p join pg_namespace n on n.oid=p.pronamespace
   where n.nspname='public' and p.proname in ('nn_owner_session_create','nn_owner_session_begin_reset','nn_owner_session_finish_reset')
   and (has_function_privilege('anon',p.oid,'EXECUTE') or has_function_privilege('authenticated',p.oid,'EXECUTE')
      or not has_function_privilege('service_role',p.oid,'EXECUTE') or p.prosecdef))
 then raise exception 'Unexpected function privilege'; end if;
 if exists(select 1 from pg_class c join pg_namespace n on n.oid=c.relnamespace
   where n.nspname='public' and c.relname in ('nn_owner_sessions','nn_owner_session_control') and not c.relrowsecurity)
 then raise exception 'Missing RLS'; end if;
end $$;
set local role service_role;
do $$
declare stamp timestamptz; g bigint; i int;
begin
 stamp:=clock_timestamp();
 insert into public.nn_owner_sessions values(repeat('e',64),repeat('a',64),stamp-interval '2 minutes',stamp-interval '1 minute',stamp-interval '3 minutes');
 for i in 1..64 loop
  if not public.nn_owner_session_create(0,lpad(i::text,64,'0'),repeat('a',64),stamp+interval '15 minutes',stamp+interval '55 minutes',stamp)
  then raise exception 'Unexpected admission rejection'; end if;
 end loop;
 if exists(select 1 from public.nn_owner_sessions where id_hash=repeat('e',64)) then raise exception 'Expired row not purged'; end if;
 if public.nn_owner_session_create(0,repeat('f',64),repeat('a',64),stamp+interval '15 minutes',stamp+interval '55 minutes',stamp)
 then raise exception 'Capacity limit failed'; end if;
 if (select count(*) from public.nn_owner_sessions)<>64 then raise exception 'Capacity count incorrect'; end if;
 g:=public.nn_owner_session_begin_reset();
 if g is distinct from 1 or exists(select 1 from public.nn_owner_sessions) then raise exception 'Reset failed'; end if;
 if public.nn_owner_session_create(g,repeat('f',64),repeat('a',64),stamp+interval '15 minutes',stamp+interval '55 minutes',stamp)
 then raise exception 'Reset fence failed'; end if;
 if public.nn_owner_session_begin_reset() is not null then raise exception 'Concurrent reset permitted'; end if;
 if public.nn_owner_session_finish_reset(0) then raise exception 'Wrong generation released fence'; end if;
 if not public.nn_owner_session_finish_reset(g) then raise exception 'Correct generation did not release fence'; end if;
 if public.nn_owner_session_create(0,repeat('f',64),repeat('a',64),stamp+interval '15 minutes',stamp+interval '55 minutes',stamp)
 then raise exception 'Stale generation accepted'; end if;
 if not public.nn_owner_session_create(g,repeat('f',64),repeat('a',64),stamp+interval '15 minutes',stamp+interval '55 minutes',stamp)
 then raise exception 'New generation rejected'; end if;
end $$;
rollback;

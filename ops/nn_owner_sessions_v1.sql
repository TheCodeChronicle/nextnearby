-- Apply once to an isolated database first. Deploy code with the flag off.
-- Requires pg_cron (already installed by the NextNearby recovery migration).
-- Ephemeral session data and the generation fence are excluded from backups.
begin;
create table public.nn_owner_sessions (
 id_hash text primary key check (id_hash ~ '^[0-9a-f]{64}$'),
 sealed text not null check (length(sealed) between 40 and 16384),
 until_at timestamptz not null,
 hard_at timestamptz not null,
 checked_at timestamptz not null,
 check (until_at <= hard_at and checked_at <= hard_at)
);
create index nn_owner_sessions_expiry on public.nn_owner_sessions(until_at);
create table public.nn_owner_session_control (
 singleton boolean primary key default true check (singleton),
 generation bigint not null default 0 check (generation between 0 and 9007199254740991),
 blocked_until timestamptz
);
insert into public.nn_owner_session_control(singleton) values(true);
alter table public.nn_owner_sessions enable row level security;
alter table public.nn_owner_session_control enable row level security;
revoke all on public.nn_owner_sessions,public.nn_owner_session_control from public,anon,authenticated,service_role;
grant select,insert,update,delete on public.nn_owner_sessions to service_role;
grant select,update on public.nn_owner_session_control to service_role;

-- The singleton row serializes admission and recovery invalidation across workers.
-- The bound applies to persisted MFA sessions globally, not legacy memory sessions.
create function public.nn_owner_session_create(p_generation bigint,p_id_hash text,p_sealed text,
 p_until_at timestamptz,p_hard_at timestamptz,p_checked_at timestamptz)
returns boolean language plpgsql security invoker set search_path='' as $$
declare state public.nn_owner_session_control%rowtype; stamp timestamptz;
begin
 select * into strict state from public.nn_owner_session_control where singleton for update;
 stamp:=clock_timestamp();
 if state.generation is distinct from p_generation or state.blocked_until>stamp then return false; end if;
 if p_until_at is null or p_hard_at is null or p_checked_at is null
    or p_until_at<=stamp or p_until_at>p_hard_at or p_hard_at>stamp+interval '55 minutes 10 seconds'
    or p_until_at>stamp+interval '15 minutes 10 seconds' or p_checked_at>stamp+interval '10 seconds'
    or p_checked_at>p_hard_at then return false; end if;
 delete from public.nn_owner_sessions where until_at<=stamp or hard_at<=stamp;
 if (select count(*) from public.nn_owner_sessions)>=64 then return false; end if;
 insert into public.nn_owner_sessions(id_hash,sealed,until_at,hard_at,checked_at)
 values(p_id_hash,p_sealed,p_until_at,p_hard_at,p_checked_at) on conflict do nothing;
 return found;
end $$;

-- Revocation and invalidation of pending sign-ins occur before password changes.
-- A bounded fence also prevents sign-ins during an interrupted recovery attempt.
create function public.nn_owner_session_begin_reset()
returns bigint language plpgsql security invoker set search_path='' as $$
declare next_generation bigint;
begin
 update public.nn_owner_session_control set generation=generation+1,
 blocked_until=clock_timestamp()+interval '10 minutes'
 where singleton and (blocked_until is null or blocked_until<=clock_timestamp())
 returning generation into next_generation;
 if not found then return null; end if;
 delete from public.nn_owner_sessions;
 return next_generation;
end $$;
create function public.nn_owner_session_finish_reset(p_generation bigint)
returns boolean language plpgsql security invoker set search_path='' as $$
begin
 update public.nn_owner_session_control set blocked_until=null
 where singleton and generation=p_generation and blocked_until>clock_timestamp();
 return found;
end $$;
revoke all on function public.nn_owner_session_create(bigint,text,text,timestamptz,timestamptz,timestamptz),
 public.nn_owner_session_begin_reset(),public.nn_owner_session_finish_reset(bigint) from public,anon,authenticated;
grant execute on function public.nn_owner_session_create(bigint,text,text,timestamptz,timestamptz,timestamptz),
 public.nn_owner_session_begin_reset(),public.nn_owner_session_finish_reset(bigint) to service_role;
select cron.schedule('nn-owner-session-expiry-v1','*/5 * * * *',
 'delete from public.nn_owner_sessions where until_at<=now() or hard_at<=now()');
commit;

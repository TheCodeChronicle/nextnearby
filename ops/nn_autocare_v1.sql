-- Only the existing service role may read the owner snapshot or commit changes.
create table public.nn_autocare (
 id smallint primary key check(id=1), revision bigint not null default 0,
 state jsonb not null default '{}' check(jsonb_typeof(state)='object' and octet_length(state::text)<2500000)
);
insert into public.nn_autocare(id) values(1);
create table public.nn_autocare_log (
 revision bigint primary key, recorded_at timestamptz not null default now(),
 event jsonb not null check(jsonb_typeof(event)='object' and octet_length(event::text)<500000)
);
alter table public.nn_autocare enable row level security;
alter table public.nn_autocare_log enable row level security;
revoke all on public.nn_autocare, public.nn_autocare_log from public,anon,authenticated,service_role;
grant select on public.nn_autocare, public.nn_autocare_log to service_role;
create function public.nn_autocare_commit(expected bigint, snapshot jsonb, entry jsonb)
returns boolean language plpgsql security definer set search_path='' as $$
begin
 update public.nn_autocare set revision=revision+1,state=snapshot where id=1 and revision=expected;
 if not found then return false; end if;
 insert into public.nn_autocare_log(revision,event) values(expected+1,entry);
 return true;
end $$;
revoke all on function public.nn_autocare_commit(bigint,jsonb,jsonb) from public,anon,authenticated;
grant execute on function public.nn_autocare_commit(bigint,jsonb,jsonb) to service_role;

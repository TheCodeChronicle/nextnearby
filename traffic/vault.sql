-- Run once in the dedicated NextNearby Supabase project.
begin;
create table public.nn_owner_vault (
 id smallint primary key check(id = 1),
 revision uuid not null,
 payload text not null check(octet_length(payload) between 80 and 5000000),
 updated_at timestamptz not null default now()
);
alter table public.nn_owner_vault enable row level security;
revoke all on public.nn_owner_vault from public, anon, authenticated, service_role;
grant select, insert, update on public.nn_owner_vault to service_role;
commit;

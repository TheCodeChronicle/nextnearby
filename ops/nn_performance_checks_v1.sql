-- Dedicated service-only performance snapshots. No visitor information.
create table if not exists public.nn_performance_checks (
 checked_at timestamptz primary key,
 pages jsonb not null check (jsonb_typeof(pages)='array' and jsonb_array_length(pages)=7)
);
alter table public.nn_performance_checks enable row level security;
revoke all on public.nn_performance_checks from public, anon, authenticated;
grant select, insert, delete on public.nn_performance_checks to service_role;

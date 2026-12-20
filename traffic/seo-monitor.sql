create table public.nn_seo_monitor (
 id smallint primary key check(id=1),
 checked_at timestamptz not null default now(),
 summary jsonb not null check(jsonb_typeof(summary)='object' and octet_length(summary::text)<50000)
);
alter table public.nn_seo_monitor enable row level security;
revoke all on public.nn_seo_monitor from public,anon,authenticated,service_role;
grant select,insert,update on public.nn_seo_monitor to service_role;
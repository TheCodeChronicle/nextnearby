create table public.nn_community_tips (
 id uuid primary key default gen_random_uuid(),
 created_at timestamptz not null default now(),
 town text not null check (char_length(town) between 1 and 100),
 kind text not null check (kind in ('announcement','opening','closure','construction','replacement','correction','event','offer')),
 subject text not null check (char_length(subject) between 1 and 160),
 source text not null check (char_length(source) between 9 and 1000 and source like 'https://%'),
 status text not null default 'pending' check (status in ('pending','reviewed','rejected')),
 reviewed_at timestamptz,
 fingerprint text not null unique check (char_length(fingerprint)=64)
);
alter table public.nn_community_tips enable row level security;
revoke all on public.nn_community_tips from public, anon, authenticated, service_role;
grant select, insert, update on public.nn_community_tips to service_role;
create index nn_community_tips_status_created_idx on public.nn_community_tips(status,created_at desc);

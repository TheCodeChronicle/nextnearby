-- NN-SEO-24: daily search history, and room for the indexing inventory to grow.
begin;
create table if not exists public.nn_seo_daily (
 day date primary key,
 collected_at timestamptz not null default now(),
 queries jsonb not null check(jsonb_typeof(queries)='array' and octet_length(queries::text)<60000),
 pages jsonb not null check(jsonb_typeof(pages)='array' and octet_length(pages::text)<60000)
);
alter table public.nn_seo_daily enable row level security;
revoke all on public.nn_seo_daily from public,anon,authenticated,service_role;
grant select,insert,delete on public.nn_seo_daily to service_role;
-- The original 50,000 byte limit cannot hold inspections for about 2,700 sitemap URLs.
alter table public.nn_seo_monitor drop constraint if exists nn_seo_monitor_summary_check;
alter table public.nn_seo_monitor add constraint nn_seo_monitor_summary_check
 check(jsonb_typeof(summary)='object' and octet_length(summary::text)<4000000);
commit;

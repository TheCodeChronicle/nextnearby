-- Proposed schema for isolated testing only; not a production migration.
-- No public RPC or direct browser access is introduced.
begin;
create schema if not exists nn_municipal_evidence;
revoke all on schema nn_municipal_evidence from public, anon, authenticated;
create function nn_municipal_evidence.valid_records(records jsonb)
returns boolean language sql immutable security invoker set search_path = '' as $evidence$
  select case when jsonb_typeof(records) = 'array' then
    jsonb_array_length(records) > 0 and not exists (
      select 1 from jsonb_array_elements(records) as r(value)
      where (r.value @> '{"claim_verified":false,"manual_review":true}') is not true
      or jsonb_typeof(r.value) is distinct from 'object'
      or r.value @> '{"publish":true}'
    )
  else false end
$evidence$;
revoke all on function nn_municipal_evidence.valid_records(jsonb) from public, anon, authenticated;
grant execute on function nn_municipal_evidence.valid_records(jsonb) to service_role;
create table nn_municipal_evidence.reviews (
  document_sha256 text primary key check (document_sha256 ~ '^[a-f0-9]{64}$'),
  payload jsonb not null,
  created_at timestamptz not null default now(),
  check (octet_length(payload::text) <= 2000000),
  check ((payload @> '{"publication_allowed":false,"claim_verified":false,"manual_review":true,"status":"review_required"}') is true),
  check ((payload->>'document_sha256' = document_sha256) is true),
  check ((payload->>'document_kind' in ('html','pdf')) is true),
  check (nn_municipal_evidence.valid_records(payload->'records'))
);
alter table nn_municipal_evidence.reviews enable row level security;
revoke all on nn_municipal_evidence.reviews from public, anon, authenticated, service_role;
grant usage on schema nn_municipal_evidence to service_role;
grant select, insert on nn_municipal_evidence.reviews to service_role;
-- Deliberately no update, delete, public API function or schema exposure.
commit;

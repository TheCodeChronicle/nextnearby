-- Proposed schema for isolated testing only; not a production migration.
-- RPC is server-only; no direct browser access.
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
-- Server-only RPC in exposed schema, using caller privileges (not definer).
create function public.nn_store_municipal_evidence(p_document_sha256 text,p_payload jsonb)
returns jsonb language plpgsql security invoker set search_path='' as $store$
declare inserted boolean; identical boolean;
begin
 if current_user <> 'service_role' then raise exception 'Forbidden' using errcode='42501'; end if;
 if p_document_sha256 is null or p_document_sha256 !~ '^[a-f0-9]{64}$' or p_payload is null then raise exception 'Invalid evidence'; end if;
 if (p_payload @> '{"schema_version":1,"publication_allowed":false,"claim_verified":false,"manual_review":true,"status":"review_required"}') is not true or (p_payload->>'document_sha256'=p_document_sha256) is not true or (p_payload->>'document_kind' in ('html','pdf')) is not true or not nn_municipal_evidence.valid_records(p_payload->'records') or octet_length(p_payload::text)>2000000 then raise exception 'Invalid evidence'; end if;
 insert into nn_municipal_evidence.reviews(document_sha256,payload) values(p_document_sha256,p_payload) on conflict(document_sha256) do nothing;
 inserted:=found;
 select r.payload=p_payload into identical from nn_municipal_evidence.reviews r where r.document_sha256=p_document_sha256;
 if identical is null or (inserted and not identical) then raise exception 'Evidence readback failed'; end if;
 return jsonb_build_object('documentSha256',p_document_sha256,'status',case when inserted then 'stored' when identical then 'duplicate' else 'metadata_conflict' end);
end $store$;
revoke all on function public.nn_store_municipal_evidence(text,jsonb) from public,anon,authenticated;
grant execute on function public.nn_store_municipal_evidence(text,jsonb) to service_role;
-- Deliberately no update, delete or private schema exposure.
-- Restricted bounded history of retained review reports, not an approval queue.
create function public.nn_list_municipal_evidence(p_limit integer default 50)
returns jsonb language plpgsql security invoker set search_path='' as $history$
declare output jsonb;
begin
 if current_user <> 'service_role' then raise exception 'Forbidden' using errcode='42501'; end if;
 if p_limit is null or p_limit not between 1 and 100 then raise exception 'Invalid limit'; end if;
 select coalesce(jsonb_agg(to_jsonb(q) order by q.created_at desc,q.document_sha256),'[]'::jsonb) into output from (
 select document_sha256,created_at,left(payload->>'document_kind',12) as document_kind,
 left(coalesce(payload->>'town',payload->>'source','Unknown'),120) as source,
 jsonb_array_length(payload->'records') as record_count
 from nn_municipal_evidence.reviews order by created_at desc,document_sha256 limit p_limit
 ) q;
 return jsonb_build_object('publication_allowed',false,'records',output,'limit',p_limit);
end $history$;
revoke all on function public.nn_list_municipal_evidence(integer) from public,anon,authenticated;
grant execute on function public.nn_list_municipal_evidence(integer) to service_role;
-- Retrieve one retained report for owner inspection only.
create function public.nn_get_municipal_evidence(p_document_sha256 text)
returns jsonb language plpgsql security invoker set search_path='' as $detail$
declare result jsonb;
begin
 if current_user <> 'service_role' then raise exception 'Forbidden' using errcode='42501'; end if;
 if p_document_sha256 is null or p_document_sha256 !~ '^[a-f0-9]{64}$' then raise exception 'Invalid fingerprint'; end if;
 select jsonb_build_object('document_sha256',document_sha256,'created_at',created_at,'report',payload,'publication_allowed',false) into result
 from nn_municipal_evidence.reviews where document_sha256=p_document_sha256;
 return result;
end $detail$;
revoke all on function public.nn_get_municipal_evidence(text) from public,anon,authenticated;
grant execute on function public.nn_get_municipal_evidence(text) to service_role;
commit;

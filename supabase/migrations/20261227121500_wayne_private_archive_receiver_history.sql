create table if not exists nn_research.sync_history (
  id bigint generated always as identity primary key,
  sha256 text, county text, run_id text, bytes integer,
  outcome text not null check (outcome in ('inserted','duplicate','rejected','verified','verify_failed')),
  detail text, created_at timestamptz not null default now()
);
create index if not exists sync_history_created on nn_research.sync_history (created_at desc);
alter table nn_research.sync_history enable row level security; -- no policies on purpose
revoke all on nn_research.sync_history from public;
do $$ declare r text; begin
  foreach r in array array['anon','authenticated','service_role'] loop
    if exists (select 1 from pg_roles where rolname=r) then
      execute format('revoke all on nn_research.sync_history from %I', r);
    end if;
  end loop;
end $$;

create function public.nn_store_research_archive(p_sha256 text, p_payload text)
returns jsonb language plpgsql security definer set search_path='' as $$
declare j jsonb; n int:=octet_length(p_payload); outcome_text text;
begin
 if n is null or n not between 1 and 2000000 or p_sha256 is distinct from encode(sha256(convert_to(p_payload,'UTF8')),'hex') then
  raise exception 'Invalid research digest or length';
 end if;
 j:=p_payload::jsonb;
 if (j @> '{"county":"wayne","schema_version":1,"publication_allowed":false,"report":{"publication_allowed":false}}'
 and jsonb_typeof(j#>'{report,records}')='array') is not true then raise exception 'Invalid research envelope'; end if;
 if exists(select from jsonb_array_elements(j#>'{report,records}') r where (r @> '{"claim_verified":false,"manual_review":true}') is not true)
 then raise exception 'Review flags required'; end if;
 insert into nn_research.archives(sha256,county,payload) values(p_sha256,'wayne',p_payload) on conflict(sha256) do nothing;
 outcome_text:=case when found then 'stored' else 'duplicate' end;
 if not exists(select from nn_research.archives a where a.sha256=p_sha256 and a.payload=p_payload and a.county='wayne') then raise exception 'Readback failed'; end if;
 insert into nn_research.sync_history(sha256,county,bytes,outcome) values(p_sha256,'wayne',n,case when outcome_text='stored' then 'inserted' else 'duplicate' end);
 return jsonb_build_object('sha256',p_sha256,'bytes',n,'status',outcome_text);
end $$;
revoke all on function public.nn_store_research_archive(text,text) from public,anon,authenticated;
grant execute on function public.nn_store_research_archive(text,text) to service_role;
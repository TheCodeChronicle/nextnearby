-- Run only in disposable database after applying draft schema.
begin;
do $$
declare d text:=repeat('a',64); p jsonb;
begin
 p:=jsonb_build_object('document_sha256',d,'document_kind','html','status','review_required','publication_allowed',false,'claim_verified',false,'manual_review',true,'records',jsonb_build_array(jsonb_build_object('claim_verified',false,'manual_review',true)));
 insert into nn_municipal_evidence.reviews(document_sha256,payload) values(d,p);
 begin
  insert into nn_municipal_evidence.reviews(document_sha256,payload) values(d,p);
  raise exception 'duplicate accepted';
 exception when unique_violation then null; end;
 if not exists(select 1 from nn_municipal_evidence.reviews where document_sha256=d and payload=p) then raise exception 'original lost'; end if;
 for p in select value from jsonb_array_elements('[{},{"claim_verified":false},{"claim_verified":true,"manual_review":true},{"claim_verified":false,"manual_review":true,"publish":true},null,42]'::jsonb) loop
   if nn_municipal_evidence.valid_records(jsonb_build_array(p)) then raise exception 'invalid record accepted: %',p; end if;
 end loop;
 if nn_municipal_evidence.valid_records('[]'::jsonb) or nn_municipal_evidence.valid_records(null) then raise exception 'empty records accepted'; end if;
 if has_schema_privilege('anon','nn_municipal_evidence','USAGE') or has_schema_privilege('authenticated','nn_municipal_evidence','USAGE') then raise exception 'client schema access'; end if;
 if has_table_privilege('anon','nn_municipal_evidence.reviews','SELECT') or has_table_privilege('authenticated','nn_municipal_evidence.reviews','INSERT') or has_table_privilege('service_role','nn_municipal_evidence.reviews','UPDATE') or has_table_privilege('service_role','nn_municipal_evidence.reviews','DELETE') then raise exception 'unexpected privilege'; end if;
 if not (select relrowsecurity from pg_class where oid='nn_municipal_evidence.reviews'::regclass) then raise exception 'RLS disabled'; end if;
end $$;
-- Exercise actual role boundaries, not only catalog privileges.
set local role anon;
do $access$ begin
 begin
  perform count(*) from nn_municipal_evidence.reviews;
  raise exception 'anonymous read unexpectedly succeeded';
 exception when insufficient_privilege then null; end;
end $access$;
reset role;
set local role authenticated;
do $access$ begin
 begin
  perform count(*) from nn_municipal_evidence.reviews;
  raise exception 'authenticated read unexpectedly succeeded';
 exception when insufficient_privilege then null; end;
end $access$;
reset role;
set local role service_role;
do $access$ begin
 if not exists(select 1 from nn_municipal_evidence.reviews where document_sha256=repeat('a',64)) then
  raise exception 'server readback failed';
 end if;
 begin
  delete from nn_municipal_evidence.reviews where document_sha256=repeat('a',64);
  raise exception 'server deletion unexpectedly succeeded';
 exception when insufficient_privilege then null; end;
 begin
  update nn_municipal_evidence.reviews set payload='{}'::jsonb where document_sha256=repeat('a',64);
  raise exception 'server update unexpectedly succeeded';
 exception when insufficient_privilege then null; end;
end $access$;
reset role;
-- Exercise the server-only RPC under real roles.
set local role anon;
do $rpc$ begin
 begin
  perform public.nn_store_municipal_evidence(repeat('b',64),'{}'::jsonb);
  raise exception 'anonymous RPC unexpectedly succeeded';
 exception when insufficient_privilege then null; end;
end $rpc$;
reset role;
set local role authenticated;
do $rpc$ begin
 begin
  perform public.nn_store_municipal_evidence(repeat('b',64),'{}'::jsonb);
  raise exception 'authenticated RPC unexpectedly succeeded';
 exception when insufficient_privilege then null; end;
end $rpc$;
reset role;
set local role service_role;
do $rpc$
declare d text:=repeat('b',64); p jsonb; response jsonb;
begin
 p:=jsonb_build_object('schema_version',1,'document_sha256',d,'document_kind','html','status','review_required','publication_allowed',false,'claim_verified',false,'manual_review',true,'records',jsonb_build_array(jsonb_build_object('claim_verified',false,'manual_review',true)));
 response:=public.nn_store_municipal_evidence(d,p);
 if (response->>'status') is distinct from 'stored' or (response->>'documentSha256') is distinct from d then raise exception 'storage response mismatch'; end if;
 if (public.nn_store_municipal_evidence(d,p)->>'status') is distinct from 'duplicate' then raise exception 'duplicate not detected'; end if;
 if (public.nn_store_municipal_evidence(d,p||'{"source":"changed"}'::jsonb)->>'status') is distinct from 'metadata_conflict' then raise exception 'conflict not detected'; end if;
 if not exists(select 1 from nn_municipal_evidence.reviews where document_sha256=d and payload=p) then raise exception 'original evidence changed'; end if;
 begin
  perform public.nn_store_municipal_evidence(d,p||'{"publication_allowed":true}'::jsonb);
  raise exception 'publishable evidence accepted' using errcode='XX000';
 exception when raise_exception then null; end;
end $rpc$;
reset role;
rollback;

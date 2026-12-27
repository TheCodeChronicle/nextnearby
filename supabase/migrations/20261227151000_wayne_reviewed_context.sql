create or replace function public.nn_wayne_archive_summary() returns jsonb
language sql stable security definer set search_path='' as $$
 with recent as (
 select a.payload,h.created_at,h.outcome
 from nn_research.sync_history h join nn_research.archives a using(sha256)
 where h.county='wayne' and a.county='wayne' and h.outcome in ('inserted','duplicate')
 order by h.id desc limit 1
 ), items as (
 select r from recent cross join lateral jsonb_array_elements(payload::jsonb#>'{report,records}') r
 )
 select jsonb_build_object(
 'archives',(select count(*) from nn_research.archives where county='wayne'),
 'bytes',(select coalesce(sum(octet_length(payload)),0) from nn_research.archives where county='wayne'),
 'lastSync',(select created_at from recent),
 'outcome',(select outcome from recent),
 'review',(select count(*) from items where r->'manual_review'='true'::jsonb),
 -- Only individually reviewed text on the original page and document can match.
 'policy',(select count(*) from items where r->>'review_status'='unmatched'
 and encode(sha256(convert_to((r->>'sha256')||':'||(r->>'page')||':'||(r->>'excerpt'),'UTF8')),'hex') in (
 '1735d4fd3195929ca11522fe006567ef9848aeafdaa2471d79ba005115b29660',
 '3fcb09cfd8391598677f800c468ac170523731d69c60e52fd9c6491f0d911a86',
 'a66dd1c3665f81c9051aa297da14a7d91faaf75c5abbd2a66198c644d19ee2a7',
 '52f525ee665dd6d070841226c13e712c1c510e906d888c1980354c6a4910017e',
 '4de4041cd10039ebfb276eec1f41f410c95ba2488d09cec3978853754faa38ad',
 '2e97c05db7450ba0fa5cd786890bb14635e28cc07570649b19dacc49e17ca3d3',
 '6b96412bd62f28cb527b541c05ba72a219039e8d0cf3d9f9d92b192783debe98',
 'f0d283c3ddeb0faa95100b83482c5b0955d380f2f0d44cdabe3db6b2585d7452',
 'cccb8a1a1820b9ec2e72a1398c7810a6c3f23a33ee2c5b1ecb557b72ba16adf8',
 'b4fa3e5a9d0d2a2296301aceb9c98be1122ece1a1315baa1336e399319ddc88d',
 'f29682f125c55a54b4fcec11f50037eacf4b2aa15c467fb8a22d380c161824a6',
 'a9067f5d750ac6f9a23bce2af94959b27f29be892412aff64bb2c5a14113976d',
 '05afa76327444191c3bd6a967fc292a36d48e7c7be655ebcaa601acc9f31f583',
 '0cb3842bcdac2e3dadc468458309bf3f51c1db962f505d6b144a60deded41ba1',
 '80b3d76c1fae5d01d8b765681224e3da7bfc1b23b0edd8445be5d9f0b92a6b0a',
 '680910570ff8069d7c73ec8348c81dd05f9f53f83acc1d6718381da2e6171e16',
 '91f0f5d6b551bf1ba5b13b011968e16fa849b373f75d9639c86709cd9b32d428',
 '70fc12c6dd935a3340c75bec8a4b0281f620b66cf04f2fe64799dd8822536c57',
 '6929ca6db3d5ac6a9bd42ea1e8a10bc6dc2b74a2d0d4ebf813a64f6888d87803',
 'c5e75fc8f74b1539edfa843ee4dcb5f5c41b38a2fceb8dee6ccf88052fd3ee44',
 'cef3e037f1eaf71a76c248744573c6b2e94f762e1c1cf356cba38391c0000a9a',
 '849959ee4ceda4376183f3c52c74ac8ac4e87e09df9f758c414443bdc484179b',
 'a1ca0ffc199317f506cf354d56362402d7c7886643d15bd4ea8d7f577009d348',
 '200d29288b7c3aa857ac0c457eb03272a45bd84373f42990fcb92264a46bddb2',
 '7a432a8a225c42d5d9f1dc3a86360808bfd7b3acde29551c51e7a57f83c1e6d9',
 'fb5104a826224843d56a4db62ef06b11ce02c056e000029b01f9b3655b9241c2',
 '1c96e8908440f610071e505ed5cc379ace88c9a2788ed6ac1e239d1d30cb41f9',
 '28ed05bcf60c5e4254333578a57c9f5a76311a1a19672c3bebc8656ff23d8ed0',
 'cb59f274893b020d0d1cb9e6a0386d43b857a025c56184545ed94f2eccab08f5',
 '200df7757625611ce0155a78c5b198d839a8b0310050afd877c8a851681311bb',
 'e433f35d74e2abe7efaffa5f6956094d4c3d208236db65e590197df8d1dfcebb')),
 'unmatched',(select count(*) from items where r->>'review_status'='unmatched')
 )
$$;
revoke all on function public.nn_wayne_archive_summary() from public,anon,authenticated;
grant execute on function public.nn_wayne_archive_summary() to service_role;
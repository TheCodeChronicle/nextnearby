create function public.nn_wayne_archive_summary() returns jsonb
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
 'unmatched',(select count(*) from items where r->>'review_status'='unmatched')
 )
$$;
revoke all on function public.nn_wayne_archive_summary() from public,anon,authenticated;
grant execute on function public.nn_wayne_archive_summary() to service_role;
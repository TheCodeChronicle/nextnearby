-- Non-destructive daily archive refresh and bounded encrypted snapshot retention.
-- Monthly totals remain private; hourly source records are never deleted here.
create function nn_analytics_private.refresh_monthly_archive()
returns jsonb language plpgsql security invoker set search_path=pg_catalog set timezone='UTC' as $$
declare changed bigint; stamp timestamptz; restored bigint; expected bigint;
begin
 perform pg_advisory_xact_lock(77603109);
 changed:=nn_analytics_private.stage_monthly_totals();
 stamp:=nn_recovery.capture_monthly();
 restored:=nn_recovery.drill_monthly(stamp);
 select count(*) into expected from nn_analytics_private.monthly_totals;
 if restored<>expected then raise exception 'Monthly recovery count mismatch'; end if;
 delete from nn_recovery.monthly_snapshots where captured in
 (select captured from nn_recovery.monthly_snapshots order by captured desc offset 14);
 return jsonb_build_object('changed',changed,'restored',restored,'captured',stamp);
end $$;
revoke all on function nn_analytics_private.refresh_monthly_archive() from public,anon,authenticated,service_role;

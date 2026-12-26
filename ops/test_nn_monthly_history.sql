\ir nn_monthly_history.sql
do $$
begin
 if has_function_privilege('anon','public.nn_monthly_history()','EXECUTE') or has_function_privilege('authenticated','public.nn_monthly_history()','EXECUTE') then raise exception 'Public report exposure'; end if;
 if not has_function_privilege('service_role','public.nn_monthly_history()','EXECUTE') then raise exception 'Service report unavailable'; end if;
 if has_table_privilege('service_role','nn_analytics_private.monthly_totals','SELECT') then raise exception 'Direct archive exposure'; end if;
end $$;
insert into nn_analytics_private.monthly_totals values
 ((date_trunc('month',now(),'UTC')-interval '37 months')::date,'view',100),
 ((date_trunc('month',now(),'UTC')-interval '1 month')::date,'private_fixture',100);
set role service_role;
do $$
begin
 if (select count(*) from public.nn_monthly_history())<>2 or (select sum(total) from public.nn_monthly_history())<>9 then raise exception 'Projection mismatch'; end if;
end $$;
reset role;

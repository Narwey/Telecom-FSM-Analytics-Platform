\set ON_ERROR_STOP on
begin;
do $$
declare
    tenant integer;
    relation record;
    visible_rows bigint;
    outside_tenant bigint;
begin
    for tenant in 1..3 loop
        execute format('set local role fsm_tenant_%s',tenant);
        if has_schema_privilege(current_user,'raw_oltp','usage') then
            raise exception 'Reader can access OLTP';
        end if;
        for relation in
            select table_name,
                   case when bool_or(column_name='tenant_id') then 'tenant_id'
                        when bool_or(column_name='tenant_key') then 'tenant_key' end as scope
            from information_schema.columns where table_schema='gold' group by table_name
        loop
            if relation.table_name='dim_date' then continue; end if;
            if relation.scope is null then raise exception 'Missing tenant scope on %',relation.table_name; end if;
            execute format('select count(*),count(*) filter(where %I::text is distinct from $1) from gold.%I',
                           relation.scope,relation.table_name)
                into visible_rows,outside_tenant using
                    case when relation.scope='tenant_id' then tenant::text else tenant || '/' || tenant end;
            if visible_rows=0 or outside_tenant<>0 then
                raise exception 'Tenant % visibility failure on %',tenant,relation.table_name;
            end if;
        end loop;
        if (select count(*) from information_schema.tables where table_schema='gold')<>12 then
            raise exception 'Reader cannot see all twelve Gold relations';
        end if;
        execute 'reset role';
    end loop;
end $$;
rollback;

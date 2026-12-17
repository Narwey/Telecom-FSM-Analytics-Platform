\set ON_ERROR_STOP on
\getenv fsm_password FSM_PASSWORD
\getenv bi_password BI_PASSWORD
\getenv meta_password META_PASSWORD
create role fsm login password :'fsm_password';
create role bi_reader login password :'bi_password';
create role fsm_tenant_readers nologin;
create role fsm_tenant_1 nologin in role fsm_tenant_readers;
create role fsm_tenant_2 nologin in role fsm_tenant_readers;
create role fsm_tenant_3 nologin in role fsm_tenant_readers;
create role airflow_meta login password :'meta_password';
create database airflow_meta owner airflow_meta;
revoke connect on database airflow_meta from public;
revoke connect on database telecom_fsm from public;
grant connect on database telecom_fsm to fsm, bi_reader;
grant connect on database telecom_fsm to fsm_tenant_readers;
grant create on database telecom_fsm to fsm;
set role fsm;
create schema raw_oltp;
create schema bronze;
create schema silver;
create schema gold;
create schema audit;
grant usage on schema gold to bi_reader;
alter default privileges in schema gold grant select on tables to bi_reader;
grant usage on schema gold to fsm_tenant_readers;
alter default privileges in schema gold grant select on tables to fsm_tenant_readers;

create table raw_oltp.seed_batches (
    batch text primary key, seed bigint, new_tickets integer, updated_tickets integer,
    simulation_time timestamptz not null, anomaly_rate double precision,
    requested_updates integer not null, incremental boolean not null
);
create table raw_oltp.changes (
    change_id bigint generated always as identity primary key,
    entity text not null, tenant_id integer not null, source_id text not null,
    updated_at timestamptz not null, payload jsonb not null
);
create function raw_oltp.capture_change() returns trigger language plpgsql as $$
begin
    insert into raw_oltp.changes(entity,tenant_id,source_id,updated_at,payload)
    values (tg_table_name,new.tenant_id,new.id,new.updated_at,to_jsonb(new));
    return null;
end $$;
create table raw_oltp.tenants (
    tenant_id integer not null, id text not null, name text,
    updated_at timestamptz not null, primary key (tenant_id,id)
);
create trigger journal after insert or update on raw_oltp.tenants
for each row execute function raw_oltp.capture_change();
create table raw_oltp.regions (
    tenant_id integer not null, id text not null, name text,
    updated_at timestamptz not null, primary key (tenant_id,id)
);
create trigger journal after insert or update on raw_oltp.regions
for each row execute function raw_oltp.capture_change();
create table raw_oltp.intervention_types (
    tenant_id integer not null, id text not null, name text,
    updated_at timestamptz not null, primary key (tenant_id,id)
);
create trigger journal after insert or update on raw_oltp.intervention_types
for each row execute function raw_oltp.capture_change();
create table raw_oltp.sla_rules (
    tenant_id integer not null, id text not null, hours integer,
    updated_at timestamptz not null, primary key (tenant_id,id)
);
create trigger journal after insert or update on raw_oltp.sla_rules
for each row execute function raw_oltp.capture_change();
create table raw_oltp.clients (
    tenant_id integer not null, id text not null, name text, region_id text, city text, latitude double precision, longitude double precision,
    updated_at timestamptz not null, primary key (tenant_id,id)
);
create trigger journal after insert or update on raw_oltp.clients
for each row execute function raw_oltp.capture_change();
create table raw_oltp.technicians (
    tenant_id integer not null, id text not null, name text, region_id text,
    updated_at timestamptz not null, primary key (tenant_id,id)
);
create trigger journal after insert or update on raw_oltp.technicians
for each row execute function raw_oltp.capture_change();
create table raw_oltp.tickets (
    tenant_id integer not null, id text not null, ticket_id bigint not null, client_id text, technician_id text, type_id text, priority text, status text, created_at timestamptz, assigned_at timestamptz, started_at timestamptz, resolved_at timestamptz, closed_at timestamptz,
    updated_at timestamptz not null, primary key (tenant_id,id)
);
create trigger journal after insert or update on raw_oltp.tickets
for each row execute function raw_oltp.capture_change();
create table raw_oltp.events (
    tenant_id integer not null, id text not null, ticket_id bigint not null, sequence integer, status text, event_at timestamptz,
    updated_at timestamptz not null, primary key (tenant_id,id)
);
create trigger journal after insert or update on raw_oltp.events
for each row execute function raw_oltp.capture_change();
alter table raw_oltp.clients add foreign key(tenant_id,region_id) references raw_oltp.regions;
alter table raw_oltp.technicians add foreign key(tenant_id,region_id) references raw_oltp.regions;
alter table raw_oltp.tickets add foreign key(tenant_id,client_id) references raw_oltp.clients;
alter table raw_oltp.tickets add foreign key(tenant_id,type_id) references raw_oltp.intervention_types;
create table bronze.records (
    like raw_oltp.changes including constraints,
    batch text not null, ingested_at timestamptz not null default now(),
    primary key (change_id)
);
create index on bronze.records(entity, tenant_id, source_id, change_id desc);
create table audit.checkpoint (stream text primary key, watermark bigint not null);
insert into audit.checkpoint values ('changes',0);
create table audit.batches (
    batch text primary key, lower_id bigint, upper_id bigint, source_rows bigint,
    inserted_rows bigint, committed_at timestamptz default clock_timestamp()
);
create table audit.pipeline_runs (
    run_id text primary key, started_at timestamptz default clock_timestamp(),
    finished_at timestamptz, status text, error text,
    duration_seconds double precision generated always as
      (extract(epoch from (finished_at-started_at))) stored
);
create table audit.quality_results (
    run_id text, check_name text, observed bigint, passed boolean,
    measured_at timestamptz default clock_timestamp(), primary key(run_id,check_name)
);

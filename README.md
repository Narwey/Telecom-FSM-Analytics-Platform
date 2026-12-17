# Telecom FSM Analytics Platform

A locally reproducible field-service analytics warehouse for three fictional Moroccan telecom operators. An operations manager can track the open queue, see which technicians carry it, measure SLA outcomes and locate concentrations of incidents. Every address, client and technician in the simulation is synthetic.

## Architecture

```mermaid
flowchart LR
    G[Seeded Python generator] --> O[raw_oltp tables]
    O --> J[Transactional change journal]
    J --> I[Checkpointed ingestion]
    I --> B[Bronze immutable images]
    I --> A[Audit checkpoint and batches]
    B --> S[Silver ticket and event validation]
    S --> Q[Audit rejected records]
    S --> F[Gold stars and marts]
    F --> P[Power BI Import]
    D[Airflow LocalExecutor] --> I
    D --> T[dbt run and test]
    T --> S
    D --> V[KPI reconciliation]
    V --> A
```

PostgreSQL hosts the operational simulation and the warehouse in separate schemas of telecom_fsm. A second database named airflow_meta isolates scheduler metadata on the same server. One named volume persists both databases. Airflow logs and analytics snapshots use separate volumes.

## Run locally

Use Linux with Docker Engine and the Compose plugin, or Docker Desktop with WSL2 integration enabled for Ubuntu. Run the commands in a shell with GNU Make. Allow about 4–8 GB RAM for Docker. Power BI Desktop on Windows is only needed for report authoring. The checkout path must be shared with Docker Desktop.

```sh
cp .env.example .env
make up
make test
make seed
make pipeline
make verify
make seed-incremental
make ingest
make replay
make dbt-test
make verify
```

The first build downloads PostgreSQL and Airflow images and installs the pinned analytics packages. The compiled dbt adapter runs in its own virtual environment. Copy the environment file once. Choose unused ports and URL-safe local passwords before first startup. The example binds PostgreSQL to localhost:5433 and the Airflow UI to localhost:8080. Sign into Airflow as admin with AIRFLOW_ADMIN_PASSWORD.

`make up` starts services and migrates Airflow metadata. `make seed` creates a named, atomic initial source batch. `make pipeline` triggers the scheduler and waits for the terminal DAG state. The incremental walkthrough first ingests new records and then reuses that watermark batch ID in `make replay`, rebuilds the warehouse and verifies the result. To run all incremental stages through Airflow instead, execute `make pipeline` after seeding the delta.

| Command | Effect |
|---|---|
| make seed-incremental BATCH=week-2 COUNT=500 UPDATES=100 | Create a new named source batch. Reusing a committed ID replays the original generation result. |
| make ingest | Copy committed changes above the persisted sequence watermark. |
| make dbt-run / make dbt-test | Build transformations / run warehouse assertions. |
| make test | Run unit tests. Integration tests require a populated warehouse and the opt-in below. |
| make verify | Print JSON with counts, rejection reasons, batch intervals, quality checks and PASS/FAIL. Persist each quality result and exit nonzero on failure. |
| make logs / make down | Follow service logs / stop the stack and retain volumes. |
| make reset | **Destructive.** Remove this Compose project's containers and named volumes, including databases, logs and snapshots. |

```sh
docker compose exec -T -e FSM_INTEGRATION=1 scheduler /opt/airflow/fsm-env/bin/python -m pytest -q -p no:cacheprovider
docker compose exec -T scheduler /opt/airflow/fsm-env/bin/python scripts/generate_telecomm_data.py --help
```

## Stack

| Component | Selected version |
|---|---|
| PostgreSQL | 15.12 |
| Apache Airflow / executor / image Python | 2.10.5 / LocalExecutor / 3.11 |
| dbt-core / dbt-postgres | 1.9.8 / 1.9.0 |
| Faker / NumPy / pandas | 37.1.0 / 2.2.4 / 2.2.3 |
| SQLAlchemy / psycopg | 2.0.40 / 3.2.6 |
| pytest / Ruff | 8.3.5 / 0.11.4 |

Direct and resolved transitive analytics dependencies are pinned in requirements.txt. Docker Compose, GNU Make and Power BI Desktop are host tools. The deployment adapts the documented Airflow Compose initialization pattern to a single local scheduler with two execution slots. [Airflow 2.10.5 Docker guide](https://airflow.apache.org/docs/apache-airflow/2.10.5/howto/docker-compose/index.html) · [dbt-postgres 1.9.0](https://pypi.org/project/dbt-postgres/1.9.0/)

## Data and ingestion

The initial seed covers all of 2024 with 15,000 tenant-ticket identifiers, 2,250 clients, 120 technicians, five regions, ten cities and six service types. Client density is highest in Casablanca. City-centered clusters, technician region assignments, unequal technician selection weights, service type weights, seasonal and weekday weights, and priority-specific elapsed times drive the simulation. UTC timestamps include creation, assignment, start, resolution, closure and source modification. The history follows explicit lifecycle transitions, including successful resolutions after reopening. The seed and anomaly rate are CLI arguments. The default anomaly probability is 0.025 per corruption opportunity. Duplicate ticket copies use one third of that probability.

A source trigger writes a full row image in the same transaction as each insert or update. It retains the tenant, physical record identifier and business update time. Every distinct source batch has a persistent ID. The ingestion transaction serializes checkpoint readers, obtains a consistent upper journal boundary and appends the interval to Bronze. A unique sequence ID protects against duplicate ingestion. The batch row, Bronze writes and checkpoint commit together. On error all three roll back. A retry with a committed batch ID returns its original bounds. A correction to a previously delivered source row may have an older timestamp than the last global extraction and still has a new journal sequence.

## Transformation and quality

Bronze stores unchanged JSON row images and ingestion metadata. The current_records view picks the latest arrival for each physical source record. Silver casts data, normalizes priority and status, ranks duplicate business tickets by source update time and arrival order, validates tenant references, and checks event order and the latest lifecycle state. Every current physical ticket becomes either an accepted ticket or a classified audit rejection linked to its Bronze change ID. Quarantine includes discarded duplicate copies, invalid priorities, invalid time ordering and inconsistent histories. Invalid event histories exclude the affected ticket and its events from Gold. Historical images remain available in Bronze.

Missing resolution on a resolved ticket is severe. Missing closure with a valid resolution is a flag. No synthetic fallback timestamps enter KPIs. Orphan technician IDs map to a tenant-specific unknown member. A null assignment gets an unassigned member. Missing and invalid coordinates suppress the map point while preserving the ticket in regional totals. dbt generic and singular tests target accepted warehouse invariants. Expected raw defects have positive counts in the verification report.

## Gold star and data dictionary

```mermaid
erDiagram
    DIM_TENANTS ||--o{ FACT_INTERVENTIONS : owns
    DIM_CLIENTS ||--o{ FACT_INTERVENTIONS : requests
    DIM_REGIONS ||--o{ FACT_INTERVENTIONS : location
    DIM_TECHNICIANS ||--o{ FACT_INTERVENTIONS : responsible
    DIM_INTERVENTION_TYPES ||--o{ FACT_INTERVENTIONS : category
    DIM_DATE ||--o{ FACT_INTERVENTIONS : created_or_resolved
    DIM_DATE ||--o{ FACT_TICKET_EVENTS : event_date
    FACT_INTERVENTIONS ||--|{ FACT_TICKET_EVENTS : lifecycle
```

| Relation | Grain and fields used in reporting |
|---|---|
| dim_date | One UTC calendar day. date_key, month_start, year and ISO weekday. |
| dim_tenants | One SaaS tenant. tenant_key, local ID and display name. |
| dim_clients | One client per tenant. client_key, region ID, city and validated coordinate pair. |
| dim_regions | One administrative region per tenant. region_key and region name. |
| dim_technicians | One technician per tenant plus unknown/unassigned members. technician_key, name, assigned region ID. |
| dim_intervention_types | One service type per tenant. type_key and service name. |
| fact_interventions | One accepted tenant and business ticket. ticket_key, dimension keys, current state, priority, operational timestamps, SLA deadline/state, elapsed hours, reopening count and quality flags. |
| fact_ticket_events | One accepted tenant-local transition ID. event_key, ticket_key, sequence, state, event time and shared dimension keys. |
| mart_ticket_tracking | One accepted ticket with integer KPI contributions for totals, workload, SLA, reopening and first-time fix. |
| mart_technician_performance | One creation date × tenant × responsible technician. Additive volumes, resolution hours and rate components. |
| mart_sla_monitoring | One creation date × tenant × region × type × priority × SLA state. Counts, met numerator and resolved-eligible denominator. |
| mart_field_operations_map | One accepted ticket with tenant, region, type, technician, city, validated coordinates, workload and SLA components. |

Dimensions use stable tenant-qualified text keys. Type 1 updates overwrite descriptive attributes in the next build. An event belongs to exactly one accepted ticket. In BI, filter both facts through conformed dimensions and count tickets from the ticket-grain mart. A direct join to event detail repeats ticket measures.

## KPI definitions

| KPI | Definition |
|---|---|
| Created and status counts | Count accepted tickets, grouped by current status. Created trends use created_date. Monthly resolved counts currently resolved tickets by latest resolved_date. Historical transitions to Resolved can be counted separately from events. |
| Backlog | Current Open + In Progress + Reopened. The historical month-end measure selects the last event strictly before the next day and counts tickets in those same states. |
| Assigned and workload | Assigned counts current responsible assignments including unknown references. Workload counts their current backlog. Both exclude unassigned tickets. Resolution credit goes to the final responsible technician. |
| MTTR / average resolution duration | Sum of elapsed hours from creation to the latest successful resolution divided by current resolved ticket count. Invalid or unresolved durations never enter the denominator. |
| Reopening rate | Distinct tickets ever reopened divided by tickets with at least one observed resolution. Current Reopened status counts and transition counts answer separate questions. |
| First-time fix | Among tickets observed for seven full days after first resolution, share with zero reopenings within that window, including the boundary. Immature observations have zero weight. |
| Resolved SLA | Actual latest resolution at or before creation + tenant/priority target is Met, otherwise Breached. The P1/P2/P3 defaults are 4/24/72 elapsed UTC hours. Current Cancelled tickets are Excluded. |
| Open SLA | Open, In Progress and Reopened are overdue strictly after the original deadline. The simulation clock is the maximum ingested source updated_at. On reopening, the original deadline remains active until the next resolution. Refresh alone cannot alter a resolved outcome. |
| Geographic KPIs | Count tickets by city, region and type. Heat density counts located synthetic tickets. Regional SLA and assigned backlog use the same ticket-level contributions. |

Aggregate every rate by summing its numerator and denominator first. A zero denominator produces a blank. Changing an SLA rule restates the historical classification in this Type 1 simulation.

## Orchestration, reports and operations

The manually triggered DAG checks connectivity, reads the checkpoint, ingests, runs dbt transformations, tests quality, validates Gold, optionally exports four CSVs, then records completion. Each task retries twice with a 20-second delay and a 15-minute timeout. A terminal task failure propagates to the run and records the exception when PostgreSQL is reachable. Optional export uses EXPORT_SNAPSHOTS=1 in .env and a recreated scheduler. CSVs live in /opt/airflow/state/snapshots. The scheduler never seeds sources.

Inspect the latest run with the fsm account:

```sql
select run_id,status,started_at,finished_at,duration_seconds,error
from audit.pipeline_runs order by started_at desc limit 1;
select batch,lower_id,upper_id,source_rows,inserted_rows,committed_at
from audit.batches order by committed_at desc limit 5;
```

Use the Power BI [import and relationship guide](powerbi/data_model.md), [SQL imports and validation](powerbi/bi_queries.sql), [DAX measures](powerbi/dax_measures.md) and [four-page report specification](powerbi/dashboard_design.md). The BI delivery is a reproducible Desktop build specification.

## Troubleshooting

- **Port in use.** Set PG_PORT or AIRFLOW_PORT in .env and run make up. Internal service names and ports stay fixed.
- **Database login fails after editing .env.** PostgreSQL applies the initialization SQL when creating an empty volume. Use the original credentials or change the roles in PostgreSQL. Use the destructive reset only to discard the local simulation.
- **Empty warehouse.** Run make seed followed by make pipeline. Refresh Desktop after the DAG succeeds.
- **Failed task.** Inspect the task log and audit.pipeline_runs. Retry the failed task or trigger the DAG again. Previously committed change intervals are replay-safe.
- **Unexpectedly small map count.** Compare located and total ticket counts with the regional BI query. Invalid coordinate pairs are retained in totals.
- **WSL command cannot find Docker.** Enable Docker Desktop integration for the Ubuntu distribution and run docker compose version there.

## Design limits and extensions

The journal supports inserts and updates made through the simulated source tables. Source deletes, historical dimension versions, assignment history, business-hours calendars, shared-dataset dynamic Power BI security and versioned SLA policy effective dates are future extensions. Local locking briefly pauses journal writers during ingestion. Silver and Gold rebuild per model for simplicity at portfolio scale. The architecture, permissions, consistency boundaries and failure behavior are detailed in [architecture decisions](docs/architecture_decisions.md).

The [validation record](docs/verification.md) gives the observed acceptance results.

## Repository tree

```text
telecom-fsm-analytics/
├── .dockerignore
├── .env.example
├── .gitattributes
├── .github/
│   └── workflows/
│       └── ci.yml
├── .gitignore
├── Dockerfile
├── Makefile
├── README.md
├── dags/
│   └── telecom_fsm_elt_pipeline.py
├── dbt_project/
│   ├── dbt_project.yml
│   ├── macros/
│   │   ├── generate_schema_name.sql
│   │   └── secure_gold.sql
│   ├── models/
│   │   ├── bronze/
│   │   │   ├── current_records.sql
│   │   │   └── sources.yml
│   │   ├── gold/
│   │   │   ├── dim_clients.sql
│   │   │   ├── dim_date.sql
│   │   │   ├── dim_intervention_types.sql
│   │   │   ├── dim_regions.sql
│   │   │   ├── dim_technicians.sql
│   │   │   ├── dim_tenants.sql
│   │   │   ├── fact_interventions.sql
│   │   │   ├── fact_ticket_events.sql
│   │   │   ├── mart_field_operations_map.sql
│   │   │   ├── mart_sla_monitoring.sql
│   │   │   ├── mart_technician_performance.sql
│   │   │   └── mart_ticket_tracking.sql
│   │   ├── schema.yml
│   │   └── silver/
│   │       ├── accepted_tickets.sql
│   │       ├── event_checks.sql
│   │       ├── lifecycle.sql
│   │       ├── rejected_records.sql
│   │       ├── stg_clients.sql
│   │       ├── stg_events.sql
│   │       ├── stg_intervention_types.sql
│   │       ├── stg_regions.sql
│   │       ├── stg_sla_rules.sql
│   │       ├── stg_technicians.sql
│   │       ├── stg_tenants.sql
│   │       ├── stg_tickets.sql
│   │       └── ticket_checks.sql
│   ├── packages.yml
│   ├── profiles.yml
│   └── tests/
│       ├── event_sequence.sql
│       ├── first_time_fix_window.sql
│       ├── gps_bounds.sql
│       ├── mart_reconciliation.sql
│       ├── positive_duration.sql
│       ├── quarantine_partition.sql
│       ├── reopen_consistency.sql
│       ├── resolution_chronology.sql
│       ├── sla_consistency.sql
│       ├── sla_mart_grain.sql
│       ├── sla_targets.sql
│       ├── technician_mart_grain.sql
│       ├── tenant_relationships.sql
│       └── unique_business_keys.sql
├── docker-compose.yml
├── docs/
│   ├── architecture_decisions.md
│   └── verification.md
├── powerbi/
│   ├── bi_queries.sql
│   ├── dashboard_design.md
│   ├── data_model.md
│   └── dax_measures.md
├── pyproject.toml
├── requirements.txt
├── scripts/
│   ├── generate_telecomm_data.py
│   ├── ingest_incremental.py
│   ├── pipeline_task.py
│   ├── run_dag.py
│   └── verify_pipeline.py
├── sql/
│   ├── init_db.sql
│   └── test_reader_isolation.sql
├── src/
│   └── telecom_fsm/
│       ├── __init__.py
│       ├── generator.py
│       ├── ingestion.py
│       ├── source.py
│       └── validation.py
└── tests/
    ├── test_generator.py
    ├── test_ingestion.py
    └── test_warehouse.py
```

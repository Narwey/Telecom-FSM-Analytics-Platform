# Import model

### Keeping the database online with Docker Engine inside Ubuntu WSL

If Windows reports “connection refused” after a successful test, run `wsl --list --running` in PowerShell. When this project uses Docker Engine inside Ubuntu, the Ubuntu distribution must stay running throughout the Power BI import or refresh. From the project directory in PowerShell, run the following commands and leave the terminal open during the session. The second command waits for the database container to stop and keeps the WSL session active.

```powershell
wsl -d Ubuntu -- docker compose up -d --wait postgres
wsl -d Ubuntu -- docker compose wait postgres
```

In Desktop choose Get data → PostgreSQL database. Enter `localhost:5433` (use PG_PORT if changed) and `telecom_fsm`. Choose Import and Database credentials. Sign in with `bi_reader` and BI_PASSWORD from .env. Use local unencrypted connectivity if prompted for this loopback-only sandbox. Select Gold tables in Navigator. In Power Query rename imported queries to the unqualified SQL names used in dax_measures.md. Refresh after a successful pipeline.

Use mart_ticket_tracking for the ticket fact. It includes all fact_interventions fields plus additive contributions. Import fact_ticket_events for history. Import dim_date, dim_tenants, dim_clients, dim_technicians, dim_regions and dim_intervention_types. BI queries provide individual SELECT statements for native query imports. The three specialized marts support independent extracts or reconciliation.

| Dimension key | Many side on mart_ticket_tracking | Many side on fact_ticket_events |
|---|---|---|
| dim_date.date_key | created_date active, resolved_date inactive | event_date active |
| dim_tenants.tenant_key | tenant_key | tenant_key |
| dim_clients.client_key | client_key | client_key |
| dim_regions.region_key | region_key | region_key |
| dim_intervention_types.type_key | type_key | type_key |
| dim_technicians.technician_key | technician_key | — |

Create one-to-many single-direction relationships from dimensions. Leave facts disconnected from each other. Remove auto-detected relationships between dimensions. Set calendar keys and month_start to Date, mark dim_date using date_key, and disable Auto date/time. Event times and business dates are UTC. On Desktop convert timestamptz values to UTC before dropping the offset if your client localizes them. For stable event instants the native event query supplies UTC timestamp without time zone.

Set client latitude and longitude to Decimal Number, Latitude/Longitude data categories, and Do not summarize. Use dimension columns for shared slicers. Use ticket status and priority slicers only for ticket visuals. History visuals accept date, region, type, client and tenant filters. Technician assignment represents the current responsible technician. The synthetic seed has no technician reassignment history.

The bi_reader login serves the portfolio analyst across all synthetic tenants. PostgreSQL also enforces a separate row policy for each tenant on every tenant-bearing Gold table. For a tenant-specific Import dataset, have the database administrator grant its dedicated login exactly one of fsm_tenant_1, fsm_tenant_2 or fsm_tenant_3. Import and refresh under that login. Each role sees its own dimensions, facts and aggregates, plus the shared calendar. Keep the portfolio login and multi-tenant imports restricted to internal analysts. A report slicer only selects rows already in the imported dataset.

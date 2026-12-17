# Acceptance record

The default seed is 42 and the anomaly probability is 0.025. Ticket counts use the tenant and business ticket ID together. Quarantine counts refer to physical source rows, which include duplicate copies.

## PostgreSQL 15.12 and Airflow on Docker Compose

The project ran under Ubuntu WSL2 with Docker Engine 27.2.0 and Compose 5.8.1. PostgreSQL, the scheduler and the web service passed their health checks. Port 8080 was occupied on this machine, so the local .env selects 18089 for Airflow. The example configuration defaults to 8080.

| Measured item | Initial | After delta and replay |
|---|---:|---:|
| Distinct source tickets | 15,000 | 15,500 |
| Cumulative Bronze images | 61,342 | 63,489 |
| Accepted intervention facts | 14,831 | 15,322 |
| Accepted event facts | 43,307 | 44,826 |
| Quarantined physical ticket rows | 297 | 309 |
| Ticket tracking mart rows | 14,831 | 15,322 |
| Technician performance groups | 11,664 | 12,012 |
| SLA monitoring groups | 14,048 | 14,503 |
| Geographic mart rows | 14,831 | 15,322 |

The delta inserted 500 business tickets, updated 100 existing tickets and delivered 2,147 journal images. Its replay returned the same committed interval. A subsequent scheduler-managed run recorded an empty interval and reproduced the same ticket and event counts. The initial and post-delta DAG runs both reached success. Each ran dbt transformations, tests, KPI validation and the audit completion task. A separate invocation with export enabled wrote all four mart snapshots.

The 26 models built, 49 dbt tests passed and all eight Python tests passed with integration enabled. Tests included a database transaction interrupted immediately before checkpoint advancement, named batch replay, reference corrections with late timestamps, quarantine and updates reaching Gold. All eleven final reconciliation checks returned zero violations.

The 309 quarantine rows comprised 131 duplicate copies, 59 invalid priorities, 42 invalid time orders, 39 inconsistent event histories and 38 invalid lifecycle states. The 131 copies explain why the physical quarantine count exceeds the 178 distinct business tickets excluded from Gold.

The database isolation test assumed each of the three tenant roles in turn. Every role could read all twelve Gold relations, saw rows only for its own tenant on scoped tables, and lacked access to the operational schema. Run it from WSL with `docker compose exec -T postgres psql -U postgres -d telecom_fsm < sql/test_reader_isolation.sql`.

With all report filters cleared, the SQL benchmark returned 3,432 backlog tickets, 11,113 currently resolved tickets, 7,647 met SLA outcomes and 48.71 hours MTTR. The first-time fix numerator and denominator were 10,214 and 11,777. Check these counts before comparing rounded percentages in Desktop.

All statements in powerbi/bi_queries.sql ran from Windows through 127.0.0.1:5433 as bi_reader. The Desktop model and report pages are supplied as build specifications. A hosted GitHub Actions run and interactive Power BI Desktop validation remain external checks.

## Earlier independent PostgreSQL run

An earlier implementation was also exercised on Windows with Python 3.12.2 and PostgreSQL 17 before explicitly setting the generator connection timezone to UTC. The initial ingestion loaded 61,342 journal images for 15,000 distinct tickets. The first dbt run built 26 models, returned 14,831 accepted tickets and passed the initial 46-test suite. A 500-ticket delta updated 100 existing tickets and ingested 2,147 additional images. Replaying its batch returned the original bounds (61,342, 63,489] and left the Bronze count unchanged.

After the delta the warehouse had 15,322 accepted tickets, 44,827 events and 309 rejected physical rows. The ticket and geographic marts each had 15,322 rows. The technician mart had 12,012 groups and the SLA mart 14,512. All reconciliation checks in that run passed. All BI queries executed under bi_reader, which had Gold SELECT access and lacked raw_oltp schema access. The isolated test server was stopped after the run.

Desktop report rendering, interactive slicers and DAX evaluation require Power BI Desktop. CI workflow structure was validated against the GitHub Actions workflow JSON schema. Hosted GitHub execution requires publication of the repository.

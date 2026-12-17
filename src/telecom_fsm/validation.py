import json
from uuid import uuid4
import psycopg
from psycopg import sql

TABLES = (
    "bronze.records",
    "silver.accepted_tickets",
    "audit.rejected_records",
    "gold.fact_interventions",
    "gold.fact_ticket_events",
    "gold.mart_ticket_tracking",
    "gold.mart_technician_performance",
    "gold.mart_sla_monitoring",
    "gold.mart_field_operations_map",
)
CHECKS = {
    "journal changes waiting for ingestion": """select count(*) from raw_oltp.changes
        where change_id>(select watermark from audit.checkpoint where stream='changes')""",
    "current ticket images missing from silver": """select count(*) from bronze.current_records b
        left join silver.stg_tickets s using(change_id) where b.entity='tickets' and s.change_id is null""",
    "journal rows missing from bronze": """select count(*) from raw_oltp.changes c left join bronze.records b using(change_id)
        where c.change_id<=(select watermark from audit.checkpoint where stream='changes') and b.change_id is null""",
    "duplicate fact tickets": "select count(*)-count(distinct (tenant_id,ticket_id)) from gold.fact_interventions",
    "unaccounted source rows": """select abs((select count(*) from silver.stg_tickets)-
        (select count(*) from gold.fact_interventions)-(select count(*) from audit.rejected_records))""",
    "technician mart resolution count difference": """select abs((select sum(resolved_tickets) from gold.mart_technician_performance)-
        (select count(*) from gold.fact_interventions where status='Resolved'))""",
    "SLA mart denominator difference": """select abs((select sum(sla_eligible) from gold.mart_sla_monitoring)-
        (select count(*) from gold.fact_interventions where status='Resolved'))""",
    "map ticket count difference": """select abs((select count(*) from gold.fact_interventions)-
        (select count(*) from gold.mart_field_operations_map))""",
    "stale accepted ticket states": """select count(*) from silver.accepted_tickets a left join gold.fact_interventions f
        using(tenant_id,ticket_id) where a.status is distinct from f.status or a.updated_at is distinct from f.updated_at""",
}


def verify(run_id=None):
    run_id = run_id or str(uuid4())
    with psycopg.connect() as conn:
        counts = {
            t: conn.execute(
                sql.SQL("select count(*) from {}").format(sql.Identifier(*t.split(".")))
            ).fetchone()[0]
            for t in TABLES
        }
        results = {
            name: int(conn.execute(query).fetchone()[0] or 0) for name, query in CHECKS.items()
        }
        source_tickets = conn.execute(
            "select count(distinct (tenant_id,ticket_id)) from raw_oltp.tickets"
        ).fetchone()[0]
        expected = conn.execute(
            "select coalesce(sum(new_tickets),0) from raw_oltp.seed_batches"
        ).fetchone()[0]
        results["distinct source ticket count difference"] = abs(expected - source_tickets)
        results["empty required fact or mart tables"] = sum(
            counts[t] == 0 for t in TABLES if t.startswith("gold.")
        )
        quality = dict(
            conn.execute(
                "select rejection,count(*) from audit.rejected_records group by rejection"
            ).fetchall()
        )
        for name, value in results.items():
            conn.execute(
                """insert into audit.quality_results(run_id,check_name,observed,passed) values(%s,%s,%s,%s)
                         on conflict(run_id,check_name) do update set observed=excluded.observed,passed=excluded.passed,measured_at=now()""",
                (run_id, name, value, value == 0),
            )
        conn.execute(
            """insert into audit.quality_results(run_id,check_name,observed,passed)
                     values(%s,'quarantined source rows',%s,true) on conflict(run_id,check_name)
                     do update set observed=excluded.observed, measured_at=now()""",
            (run_id, sum(quality.values())),
        )
        batches = conn.execute(
            "select batch,lower_id,upper_id,source_rows,inserted_rows from audit.batches order by committed_at"
        ).fetchall()
        seeds = conn.execute(
            "select batch,new_tickets,updated_tickets from raw_oltp.seed_batches order by simulation_time"
        ).fetchall()
        passed = all(v == 0 for v in results.values())
        print(
            json.dumps(
                dict(
                    status="PASS" if passed else "FAIL",
                    distinct_source_tickets=source_tickets,
                    run=run_id,
                    rows=counts,
                    quality_violations=results,
                    rejection_reasons=quality,
                    source_batches_new_updated=seeds,
                    ingestion_batches_low_high_read_inserted=batches,
                ),
                indent=2,
                default=str,
            )
        )
    if not passed:
        raise RuntimeError("Warehouse reconciliation failed")
    return counts

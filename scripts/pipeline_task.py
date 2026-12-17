"""Small process boundary between Airflow's environment and the analytics environment."""

import argparse
import os
from pathlib import Path

import pandas as pd
import psycopg
from sqlalchemy import create_engine
from telecom_fsm.ingestion import ingest
from telecom_fsm.validation import verify


def task(action, run_id, error=None):
    if action == "ingest":
        print(ingest(run_id))
        return
    if action == "verify":
        verify(run_id)
        return
    if action == "export":
        if os.getenv("EXPORT_SNAPSHOTS", "0") != "1":
            print("Snapshot export disabled by configuration.")
            return
        directory = Path("/opt/airflow/state/snapshots")
        directory.mkdir(exist_ok=True)
        engine = create_engine("postgresql+psycopg://")
        with engine.connect() as conn:
            for name in (
                "ticket_tracking",
                "technician_performance",
                "sla_monitoring",
                "field_operations_map",
            ):
                target = directory / f"mart_{name}.csv"
                temp = target.with_suffix(".tmp")
                pd.read_sql_query(f"select * from gold.mart_{name}", conn).to_csv(temp, index=False)
                temp.replace(target)
        engine.dispose()
        return
    with psycopg.connect() as conn:
        if action == "ready":
            conn.execute(
                """insert into audit.pipeline_runs(run_id,status) values(%s,'running')
                on conflict(run_id) do update set status='running',finished_at=null,error=null""",
                (run_id,),
            )
        elif action == "checkpoint":
            print(
                "Starting watermark:",
                conn.execute(
                    "select watermark from audit.checkpoint where stream='changes'"
                ).fetchone()[0],
            )
        elif action == "complete":
            conn.execute(
                "update audit.pipeline_runs set status='success',finished_at=clock_timestamp() where run_id=%s",
                (run_id,),
            )
        elif action == "fail":
            conn.execute(
                """insert into audit.pipeline_runs(run_id,status,finished_at,error) values(%s,'failed',clock_timestamp(),%s)
                on conflict(run_id) do update set status='failed',finished_at=excluded.finished_at,error=excluded.error""",
                (run_id, error),
            )


if __name__ == "__main__":
    p = argparse.ArgumentParser()
    p.add_argument(
        "action", choices=["ready", "checkpoint", "ingest", "verify", "export", "complete", "fail"]
    )
    p.add_argument("run_id")
    p.add_argument("--error")
    a = p.parse_args()
    task(a.action, a.run_id, a.error)

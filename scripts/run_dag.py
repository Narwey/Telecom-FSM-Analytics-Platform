"""Trigger a scheduler-managed DAG run and wait for its terminal state."""

import time
from uuid import uuid4
import subprocess

from airflow.models.dagrun import DagRun
from airflow.models.dag import DagModel
from airflow.utils.session import create_session

dag_id = "telecom_fsm_elt_pipeline"
run_id = f"manual__fsm_{uuid4().hex}"
for _ in range(60):
    with create_session() as session:
        model = session.get(DagModel, dag_id)
        if model is not None and model.is_active:
            break
    time.sleep(2)
else:
    raise SystemExit(
        "The scheduler did not register the DAG. Check airflow dags list-import-errors."
    )
subprocess.run(["airflow", "dags", "trigger", dag_id, "--run-id", run_id], check=True)
for _ in range(900):
    with create_session() as session:
        run = session.query(DagRun).filter_by(dag_id=dag_id, run_id=run_id).one()
        if run.state in ("success", "failed"):
            print(run_id, run.state)
            raise SystemExit(0 if run.state == "success" else 1)
    time.sleep(2)
raise SystemExit(f"Timed out waiting for {run_id}. Inspect scheduler logs.")

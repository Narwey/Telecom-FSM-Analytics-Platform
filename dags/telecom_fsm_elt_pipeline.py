from datetime import timedelta
import subprocess

import pendulum
from airflow import DAG
from airflow.operators.python import PythonOperator

BIN = "/opt/airflow/fsm-env/bin/"
SCRIPT = "/project/scripts/pipeline_task.py"


def execute(action, **context):
    command = (
        [BIN + "dbt", action]
        if action in ("run", "test")
        else [BIN + "python", SCRIPT, action, context["run_id"]]
    )
    subprocess.run(command, check=True, cwd="/project")


def failed(context):
    message = f"{context['task_instance'].task_id}: {context.get('exception', 'task failed')}"
    subprocess.run(
        [BIN + "python", SCRIPT, "fail", context["run_id"], "--error", message], check=True
    )


with DAG(
    "telecom_fsm_elt_pipeline",
    start_date=pendulum.datetime(2024, 1, 1, tz="UTC"),
    schedule=None,
    catchup=False,
    max_active_runs=1,
    default_args={
        "retries": 2,
        "retry_delay": timedelta(seconds=20),
        "execution_timeout": timedelta(minutes=15),
        "on_failure_callback": failed,
    },
) as dag:
    previous = None
    for name, action in [
        ("database_readiness", "ready"),
        ("read_checkpoint", "checkpoint"),
        ("ingest_changes", "ingest"),
        ("transform", "run"),
        ("quality_tests", "test"),
        ("validate_kpis", "verify"),
        ("export_snapshots", "export"),
        ("record_completion", "complete"),
    ]:
        current = PythonOperator(task_id=name, python_callable=execute, op_args=[action])
        if previous is not None:
            previous >> current
        previous = current

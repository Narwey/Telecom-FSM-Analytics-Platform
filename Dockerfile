FROM apache/airflow:2.10.5-python3.11
COPY requirements.txt /tmp/fsm-requirements.txt
RUN mkdir -p /opt/airflow/state && python -m venv /opt/airflow/fsm-env && /opt/airflow/fsm-env/bin/pip install --no-cache-dir -r /tmp/fsm-requirements.txt
ENV DBT_SEND_ANONYMOUS_USAGE_STATS=false PYTHONPATH=/project/src DBT_PROFILES_DIR=/project/dbt_project DBT_PROJECT_DIR=/project/dbt_project DBT_TARGET_PATH=/opt/airflow/state/target DBT_LOG_PATH=/opt/airflow/logs/dbt
WORKDIR /project

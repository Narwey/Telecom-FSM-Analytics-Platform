DC = docker compose
EXEC = $(DC) exec -T scheduler
PY = $(EXEC) /opt/airflow/fsm-env/bin/python
DBT = $(EXEC) /opt/airflow/fsm-env/bin/dbt
BATCH ?= delta-1
COUNT ?= 500
UPDATES ?= 100
.PHONY: up down seed seed-incremental ingest replay dbt-run dbt-test test pipeline verify logs reset

up:
	$(DC) up --build -d --wait

down:
	$(DC) down

seed:
	$(PY) scripts/generate_telecomm_data.py

seed-incremental:
	$(PY) scripts/generate_telecomm_data.py --incremental --batch "$(BATCH)" --count $(COUNT) --updates $(UPDATES)

ingest:
	$(PY) scripts/ingest_incremental.py

replay:
	$(PY) scripts/ingest_incremental.py
	$(DBT) run
	$(PY) scripts/verify_pipeline.py

dbt-run:
	$(DBT) run

dbt-test:
	$(DBT) test

test:
	$(PY) -m pytest -q -p no:cacheprovider

pipeline:
	$(EXEC) python scripts/run_dag.py

verify:
	$(PY) scripts/verify_pipeline.py

logs:
	$(DC) logs -f --tail=100 scheduler web postgres

# Destructive: permanently removes this project's databases, logs and snapshots.
reset:
	$(DC) down --volumes

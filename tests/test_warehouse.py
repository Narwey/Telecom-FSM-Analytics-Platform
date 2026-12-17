import os
from uuid import uuid4
import psycopg
import pytest
from telecom_fsm.ingestion import ingest
from telecom_fsm.source import seed
from telecom_fsm.validation import verify

pytestmark = pytest.mark.skipif(
    os.getenv("FSM_INTEGRATION") != "1", reason="Requires a seeded, transformed warehouse"
)


def test_failed_database_batch_leaves_no_checkpoint_or_audit_row(monkeypatch):
    batch = str(uuid4())
    connect = psycopg.connect
    with connect() as inspection:
        before = inspection.execute("select watermark from audit.checkpoint").fetchone()

    class InterruptedConnection(psycopg.Connection):
        def execute(self, query, *args, **kwargs):
            if isinstance(query, str) and query.startswith("update audit.checkpoint"):
                raise RuntimeError("Injected interruption after batch insert")
            return super().execute(query, *args, **kwargs)

    monkeypatch.setattr("telecom_fsm.ingestion.psycopg.connect", InterruptedConnection.connect)
    with pytest.raises(RuntimeError, match="Injected interruption"):
        ingest(batch)
    with connect() as inspection:
        assert inspection.execute("select watermark from audit.checkpoint").fetchone() == before
        assert (
            inspection.execute("select 1 from audit.batches where batch=%s", (batch,)).fetchone()
            is None
        )


def test_replay_keeps_bronze_and_facts_stable():
    with psycopg.connect() as conn:
        batch = conn.execute(
            "select batch from audit.batches order by committed_at desc limit 1"
        ).fetchone()[0]
        before = conn.execute("select count(*),max(change_id) from bronze.records").fetchone()
        assert ingest(batch)["replayed"]
        assert (
            before == conn.execute("select count(*),max(change_id) from bronze.records").fetchone()
        )
    verify()


def test_default_fixture_quarantine_and_duplicate_resolution():
    with psycopg.connect() as conn:
        reasons = dict(
            conn.execute(
                "select rejection,count(*) from audit.rejected_records group by 1"
            ).fetchall()
        )
        assert reasons["duplicate_business_key"] > 0
        assert reasons["invalid_priority"] > 0
        assert reasons["invalid_event_history"] > 0
        assert (
            conn.execute("""select count(*) from gold.fact_interventions f join audit.rejected_records r
                            using(tenant_id,ticket_id) where r.rejection='duplicate_business_key'""").fetchone()[
                0
            ]
            > 0
        )
        assert (
            conn.execute("""select count(*) from gold.fact_interventions f join silver.accepted_tickets a
                            using(tenant_id,ticket_id) where f.status<>a.status""").fetchone()[0]
            == 0
        )


def test_committed_source_batch_replays_without_new_changes():
    with psycopg.connect() as conn:
        args = conn.execute("""select batch,incremental,new_tickets,requested_updates,seed,anomaly_rate
            from raw_oltp.seed_batches order by simulation_time desc limit 1""").fetchone()
        before = conn.execute("select max(change_id) from raw_oltp.changes").fetchone()
        assert seed(*args)["replayed"]
        assert before == conn.execute("select max(change_id) from raw_oltp.changes").fetchone()


def test_delta_reaches_gold():
    with psycopg.connect() as conn:
        latest = conn.execute(
            "select simulation_time,updated_tickets from raw_oltp.seed_batches where updated_tickets>0 order by simulation_time desc limit 1"
        ).fetchone()
        if not latest:
            pytest.skip("Requires an incremental source batch")
        (changed,) = conn.execute(
            "select count(*) from gold.fact_interventions where updated_at=%s", (latest[0],)
        ).fetchone()
        assert 0 < changed <= latest[1]
        assert (
            conn.execute("select name from gold.dim_clients where tenant_id=1 and id='0'")
            .fetchone()[0]
            .endswith("(revised)")
        )

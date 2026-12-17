import psycopg


def ingest(batch=None):
    with psycopg.connect() as conn:
        low = conn.execute(
            "select watermark from audit.checkpoint where stream='changes' for update"
        ).fetchone()[0]
        # Wait for all journal writers before observing the upper sequence boundary.
        conn.execute("lock table raw_oltp.changes in share mode")
        high = conn.execute("select coalesce(max(change_id),0) from raw_oltp.changes").fetchone()[0]
        batch = batch or f"through-{high}"
        prior = conn.execute(
            "select lower_id,upper_id,inserted_rows from audit.batches where batch=%s", (batch,)
        ).fetchone()
        if prior:
            return {
                "batch": batch,
                "range": prior[:2],
                "original_inserts": prior[2],
                "replayed": True,
            }
        count = conn.execute(
            "select count(*) from raw_oltp.changes where change_id>%s and change_id<=%s",
            (low, high),
        ).fetchone()[0]
        inserted = conn.execute(
            """insert into bronze.records(change_id,entity,tenant_id,source_id,updated_at,payload,batch)
            select change_id,entity,tenant_id,source_id,updated_at,payload,%s from raw_oltp.changes
            where change_id>%s and change_id<=%s on conflict(change_id) do nothing""",
            (batch, low, high),
        ).rowcount
        if count != inserted:
            raise RuntimeError("Journal and Bronze counts diverged before checkpoint commit")
        conn.execute(
            "insert into audit.batches(batch,lower_id,upper_id,source_rows,inserted_rows) values(%s,%s,%s,%s,%s)",
            (batch, low, high, count, inserted),
        )
        conn.execute("update audit.checkpoint set watermark=%s where stream='changes'", (high,))
        return {"batch": batch, "range": (low, high), "inserted": inserted}

from datetime import timedelta
import random

import psycopg
from psycopg import sql

from telecom_fsm.generator import EPOCH, references, ticket_rows


def copy_rows(conn, entity, rows):
    if not rows:
        return
    columns = list(rows[0])
    statement = sql.SQL("copy raw_oltp.{} ({}) from stdin").format(
        sql.Identifier(entity), sql.SQL(",").join(map(sql.Identifier, columns))
    )
    with conn.cursor().copy(statement) as stream:
        for row in rows:
            stream.write_row([row[key] for key in columns])


def advance_existing(conn, limit, at):
    candidates = conn.execute(
        """
        select t.tenant_id,t.id,t.ticket_id,t.status,max(e.sequence)
        from raw_oltp.tickets t join raw_oltp.events e using(tenant_id,ticket_id)
        where t.id=t.ticket_id::text and t.status in ('Resolved','In Progress')
          and t.started_at>=t.created_at and t.priority in ('P1','P2','P3')
          and (t.status='In Progress' or t.resolved_at>=t.started_at)
        group by t.tenant_id,t.id,t.ticket_id,t.status
        order by md5(t.tenant_id::text || '/' || t.id || %s) limit %s
    """,
        (at.isoformat(), limit),
    ).fetchall()
    events = []
    for tenant, key, ticket, status, last in candidates:
        state = "Reopened" if status == "Resolved" else "Resolved"
        resolution = at if state == "Resolved" else None
        conn.execute(
            """update raw_oltp.tickets set status=%s,resolved_at=%s,closed_at=%s,
                     updated_at=%s where tenant_id=%s and id=%s""",
            (state, resolution, resolution, at, tenant, key),
        )
        events.append(
            dict(
                tenant_id=tenant,
                id=f"{ticket}-{last + 1}",
                ticket_id=ticket,
                sequence=last + 1,
                status=state,
                event_at=at,
                updated_at=at,
            )
        )
    copy_rows(conn, "events", events)
    return len(events)


def seed(batch, incremental, count, updates, seed_value, rate):
    if not batch or count < 1 or updates < 0 or not 0 <= rate <= 1:
        raise ValueError("Supply a batch ID, positive count, nonnegative updates and rate in [0,1]")
    with psycopg.connect(options="-c timezone=UTC") as conn:
        conn.execute("select pg_advisory_xact_lock(501)")
        prior = conn.execute(
            """select seed,new_tickets,anomaly_rate,requested_updates,incremental
               from raw_oltp.seed_batches where batch=%s""",
            (batch,),
        ).fetchone()
        if prior:
            if prior != (seed_value, count, rate, updates, incremental):
                raise ValueError("Batch ID already used with different parameters")
            return {"batch": batch, "replayed": True}
        start, anchor = conn.execute(
            "select coalesce(sum(new_tickets),0),max(simulation_time) from raw_oltp.seed_batches"
        ).fetchone()
        if incremental != bool(start):
            raise ValueError(
                "Initial seed requires empty sources. Incremental seed requires initial data."
            )
        base_seed = conn.execute(
            "select seed from raw_oltp.seed_batches order by simulation_time limit 1"
        ).fetchone()
        refs = references(base_seed[0] if base_seed else seed_value)
        if not incremental:
            rng = random.Random(seed_value)
            for client in refs["clients"]:
                if rng.random() < rate:
                    client["latitude"] = rng.choice([None, 130.0])
            for entity, rows in refs.items():
                copy_rows(conn, entity, rows)
        rows = ticket_rows(
            refs, seed_value + start, start, count, anchor or EPOCH, 7 if incremental else 366, rate
        )
        at = max(r["updated_at"] for r in rows["tickets"]) + timedelta(hours=1)
        changed = advance_existing(conn, updates, at) if incremental else 0
        for entity, items in rows.items():
            copy_rows(conn, entity, items)
        if incremental:
            # A historical correction arrives today with an old source timestamp.
            conn.execute("""update raw_oltp.clients set name=name || ' (revised)',
                        updated_at=updated_at+interval '1 second' where tenant_id=1 and id='0'""")
        conn.execute(
            """insert into raw_oltp.seed_batches
               (batch,seed,new_tickets,updated_tickets,simulation_time,anomaly_rate,requested_updates,incremental)
               values (%s,%s,%s,%s,%s,%s,%s,%s)""",
            (batch, seed_value, count, changed, at, rate, updates, incremental),
        )
        return {"batch": batch, "new": count, "updated": changed, "simulation_time": str(at)}

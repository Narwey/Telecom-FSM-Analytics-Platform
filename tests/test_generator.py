from telecom_fsm.generator import EPOCH, references, ticket_rows


def test_seed_is_reproducible_and_tenant_local():
    ref = references(42)
    assert references(42) == ref
    assert len(ref["clients"]) == 2250
    assert len(ref["technicians"]) == 120
    args = (ref, 42, 0, 600, EPOCH, 366, 0.1)
    sample = ticket_rows(*args)
    assert ticket_rows(*args) == sample
    tickets = sample["tickets"]
    assert len({(t["tenant_id"], t["ticket_id"]) for t in tickets}) == 600
    assert len(tickets) > 600
    assert min(t["created_at"] for t in tickets) < EPOCH.replace(month=2)
    assert max(t["created_at"] for t in tickets) > EPOCH.replace(month=12)
    assert all(t["created_at"].utcoffset().total_seconds() == 0 for t in tickets)
    assert any(t["priority"] == "P9" for t in tickets)


def test_clean_simulation_has_consistent_technician_regions():
    ref = references(1)
    clients = {(r["tenant_id"], r["id"]): r["region_id"] for r in ref["clients"]}
    technicians = {(r["tenant_id"], r["id"]): r["region_id"] for r in ref["technicians"]}
    for t in ticket_rows(ref, 7, 0, 200, EPOCH, 366, 0)["tickets"]:
        if t["technician_id"] is not None:
            assert (
                clients[t["tenant_id"], t["client_id"]]
                == technicians[t["tenant_id"], t["technician_id"]]
            )

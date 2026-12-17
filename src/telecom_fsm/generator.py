"""Seeded source simulation. Tenant-local identifiers deliberately overlap."""

from collections import defaultdict
from datetime import UTC, datetime, timedelta
import random

from faker import Faker

EPOCH = datetime(2024, 1, 1, tzinfo=UTC)
REGIONS = [
    "Casablanca-Settat",
    "Rabat-Salé-Kénitra",
    "Tanger-Tétouan-Al Hoceïma",
    "Marrakech-Safi",
    "Fès-Meknès",
]
CITIES = [
    ("Casablanca", 0, 33.57, -7.59, 30),
    ("Settat", 0, 33.0, -7.62, 4),
    ("Rabat", 1, 34.02, -6.83, 16),
    ("Kénitra", 1, 34.26, -6.58, 7),
    ("Tanger", 2, 35.76, -5.83, 12),
    ("Tétouan", 2, 35.57, -5.37, 4),
    ("Marrakech", 3, 31.63, -8.0, 11),
    ("Safi", 3, 32.30, -9.24, 3),
    ("Fès", 4, 34.03, -5.0, 9),
    ("Meknès", 4, 33.89, -5.55, 5),
]
TYPES = [
    "FTTH installation",
    "Fiber troubleshooting",
    "4G/5G antenna maintenance",
    "Network outage",
    "Preventive maintenance",
    "Equipment replacement",
]
TARGETS = {"P1": 4, "P2": 24, "P3": 72}
TENANTS = range(1, 4)


def references(seed):
    rng = random.Random(seed)
    fake = Faker("fr_FR")
    fake.seed_instance(seed)
    rows = defaultdict(list)

    def add(entity, t, key, **fields):
        rows[entity].append(dict(tenant_id=t, id=str(key), updated_at=EPOCH, **fields))

    for t in TENANTS:
        add("tenants", t, t, name=["Atlas Fibre", "Rif Réseaux", "Maghreb Terrain"][t - 1])
        for i, name in enumerate(REGIONS):
            add("regions", t, i, name=name)
        for i, name in enumerate(TYPES):
            add("intervention_types", t, i, name=name)
        for key, hours in TARGETS.items():
            add("sla_rules", t, key, hours=hours)
        for i in range(40):
            add("technicians", t, i, name=fake.name(), region_id=str(i % 5))
        for i in range(750):
            city, region, lat, lon, _ = rng.choices(CITIES, [x[-1] for x in CITIES])[0]
            add(
                "clients",
                t,
                i,
                name=fake.name(),
                region_id=str(region),
                city=city,
                latitude=round(lat + rng.gauss(0, 0.018), 5),
                longitude=round(lon + rng.gauss(0, 0.02), 5),
            )
    return rows


def ticket_rows(refs, seed, start, count, begin, days, anomaly_rate):
    rng = random.Random(seed)
    clients = {(r["tenant_id"], r["id"]): r for r in refs["clients"]}
    dates = [begin + timedelta(days=i) for i in range(days)]
    weights = [
        (0.45 if d.weekday() > 4 else 1) * (1.45 if d.month in (1, 2, 8) else 1) for d in dates
    ]
    rows = defaultdict(list)
    for n in range(start, start + count):
        t, k = n % 3 + 1, n // 3 + 1
        c = str(rng.randrange(750))
        region = int(clients[t, c]["region_id"])
        tech = str(region + 5 * rng.choices(range(8), [8, 7, 6, 5, 4, 3, 2, 1])[0])
        created = rng.choices(dates, weights)[0] + timedelta(
            hours=rng.randrange(24), minutes=rng.randrange(60)
        )
        p = rng.choices(list(TARGETS), [10, 35, 55])[0]
        h = TARGETS[p] * rng.lognormvariate(-0.4, 0.8)
        end = created + timedelta(hours=h)
        assigned = created + timedelta(hours=h * 0.1)
        started = created + timedelta(hours=h * 0.25)
        status = rng.choices(
            ["Resolved", "Open", "In Progress", "Cancelled", "Reopened"], [73, 8, 10, 5, 4]
        )[0]
        sequence = [("Open", created)]
        if status in ("In Progress", "Resolved", "Reopened"):
            sequence.append(("In Progress", started))
        if status in ("Resolved", "Reopened"):
            sequence.append(("Resolved", end))
            if status == "Reopened" or rng.random() < 0.09:
                sequence.append(("Reopened", end + timedelta(hours=2)))
                if status == "Resolved":
                    end += timedelta(hours=6)
                    sequence.extend([("In Progress", end - timedelta(hours=1)), ("Resolved", end)])
        if status == "Cancelled":
            sequence.append(("Cancelled", end))
        row = dict(
            tenant_id=t,
            id=str(k),
            ticket_id=k,
            client_id=c,
            technician_id=tech if status != "Open" else None,
            type_id=str(rng.choices(range(6), [28, 30, 8, 6, 10, 18])[0]),
            priority=p,
            status=status,
            created_at=created,
            assigned_at=assigned if status != "Open" else None,
            started_at=started if status in ("In Progress", "Resolved", "Reopened") else None,
            resolved_at=end if status == "Resolved" else None,
            closed_at=end + timedelta(minutes=10) if status == "Resolved" else None,
            updated_at=sequence[-1][1] + timedelta(minutes=15),
        )
        if rng.random() < anomaly_rate:
            defect = rng.randrange(7)
            if defect == 0:
                row["priority"] = "P9"
            if defect == 1:
                row["technician_id"] = "absent"
            if defect == 2:
                row["status"] = status.upper()
            if defect == 3:
                row["closed_at"] = None
            if defect == 4:
                row["resolved_at"] = None
            if defect == 5:
                row["resolved_at"] = created - timedelta(hours=1)
            if defect == 6 and len(sequence) > 1:
                sequence[-1] = (sequence[-1][0], created - timedelta(hours=1))
        rows["tickets"].append(row)
        if rng.random() < anomaly_rate / 3:
            rows["tickets"].append(
                dict(row, id=f"copy-{k}", updated_at=row["updated_at"] - timedelta(seconds=1))
            )
        for i, (state, at) in enumerate(sequence, 1):
            rows["events"].append(
                dict(
                    tenant_id=t,
                    id=f"{k}-{i}",
                    ticket_id=k,
                    sequence=i,
                    status=state,
                    event_at=at,
                    updated_at=row["updated_at"],
                )
            )
    return rows

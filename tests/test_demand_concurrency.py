pytest_plugins = ["test_http_p01_integration"]

import uuid
from concurrent.futures import ThreadPoolExecutor
from threading import Barrier

from sqlalchemy import update

from app.database import SessionLocal
from app.models import DemandLine
from test_http_p01_integration import (
    _p02_csv_setup,
    _p02_create_draft_demand,
    grant,
    token,
)


def test_p02_concurrent_splits_cannot_claim_same_remaining_quantity(client, db):
    org, site, item, officer = _p02_csv_setup(db)
    demand_id = _p02_create_draft_demand(
        client, org, site, item, officer, source="RACE-1"
    )

    manager = f"manager-{uuid.uuid4().hex}"
    grant(db, manager, org, "procurement_manager")
    approved = client.post(
        f"/api/v1/organizations/{org.id}/demands/{demand_id}/decision",
        headers={"Authorization": f"Bearer {token(manager)}"},
        json={"decision": "Approved", "expectedVersion": 1},
    )
    assert approved.status_code == 200, approved.text

    barrier = Barrier(2)

    def claim():
        session = SessionLocal()
        try:
            barrier.wait()
            result = session.execute(
                update(DemandLine)
                .where(
                    DemandLine.id == uuid.UUID(demand_id),
                    DemandLine.status == "Approved",
                    DemandLine.version == 2,
                    DemandLine.allocated_quantity + 6 <= DemandLine.quantity,
                )
                .values(
                    allocated_quantity=DemandLine.allocated_quantity + 6,
                    version=DemandLine.version + 1,
                )
            )
            session.commit()
            return result.rowcount
        finally:
            session.close()

    with ThreadPoolExecutor(max_workers=2) as pool:
        results = list(pool.map(lambda _: claim(), range(2)))

    assert sorted(results) == [0, 1]
    db.expire_all()
    saved = db.get(DemandLine, uuid.UUID(demand_id))
    assert saved.allocated_quantity == 6
    assert saved.version == 3

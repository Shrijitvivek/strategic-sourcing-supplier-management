pytest_plugins = ["test_http_p01_integration"]
import uuid

from test_http_p01_integration import (
    _p02_csv_setup,
    _p02_create_draft_demand,
    token,
)


def test_p02_demand_amendment_preserves_original_revision(client, db):
    from app.models import DemandLine

    org, site, item, officer = _p02_csv_setup(db)
    headers = {"Authorization": f"Bearer {token(officer)}"}
    original_id = _p02_create_draft_demand(
        client, org, site, item, officer, source="AMEND-1"
    )

    response = client.post(
        f"/api/v1/organizations/{org.id}/demands/{original_id}/amendments",
        headers=headers,
        json={
            "sourceRevision": "R2",
            "expectedVersion": 1,
            "reason": "Corrected quantity",
            "quantity": "12",
        },
    )
    assert response.status_code == 201, response.text

    body = response.json()
    original = db.get(DemandLine, uuid.UUID(original_id))
    amended = db.get(DemandLine, uuid.UUID(body["id"]))

    assert original.source_revision == "R1"
    assert original.quantity == 10
    assert original.status == "Amended"
    assert original.version == 2
    assert amended.source_revision == "R2"
    assert amended.quantity == 12
    assert amended.previous_revision_id == original.id
    assert amended.status == "Draft"

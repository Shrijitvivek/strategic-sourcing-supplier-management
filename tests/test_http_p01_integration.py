import os
import time
import uuid
from datetime import datetime, timezone

import jwt
import pytest
from fastapi.testclient import TestClient
from sqlalchemy import delete, select

os.environ.setdefault("JWT_SECRET", "p01-integration-only-secret")
os.environ.setdefault("PRIVATE_DOCUMENT_DIR", "/tmp/p01-private-documents")

from app.database import SessionLocal, get_db
from app.models import (
    AuditLog,
    BuyingUnit,
    Category,
    Membership,
    Organization,
    QualificationEvidence,
    RecordVersion,
    Site,
    Supplier,
    SupplierScopeStatus,
)
from main import app


def token(user_id):
    return jwt.encode(
        {"sub": user_id, "exp": int(time.time()) + 3600},
        os.environ["JWT_SECRET"],
        algorithm="HS256",
    )


@pytest.fixture
def db():
    session = SessionLocal()
    yield session
    session.close()


@pytest.fixture
def client(db):
    def override_db():
        yield db

    app.dependency_overrides[get_db] = override_db
    with TestClient(app) as test_client:
        yield test_client
    app.dependency_overrides.clear()


def create_org_fixture(db, suffix):
    org = Organization(code=f"ORG-{suffix}", name=f"Organization {suffix}")
    db.add(org)
    db.flush()

    unit = BuyingUnit(
        organization_id=org.id,
        code=f"BU-{suffix}",
        name=f"Buying Unit {suffix}",
    )
    db.add(unit)
    db.flush()

    site = Site(
        organization_id=org.id,
        buying_unit_id=unit.id,
        code=f"SITE-{suffix}",
        name=f"Site {suffix}",
    )
    db.add(site)
    db.flush()

    category = Category(
        organization_id=org.id,
        code=f"CAT-{suffix}",
        name=f"Category {suffix}",
    )
    db.add(category)
    db.flush()

    supplier = Supplier(
        organization_id=org.id,
        supplier_code=f"SUP-{suffix}",
        name=f"Supplier {suffix}",
    )
    db.add(supplier)
    db.flush()

    scope = SupplierScopeStatus(
        supplier_id=supplier.id,
        category_id=category.id,
        site_id=site.id,
        status="qualified",
        effective_from=datetime.now(timezone.utc),
        rule_version="1.0",
        authorized_by="test",
    )
    db.add(scope)
    db.flush()
    db.commit()
    return org, unit, site, category, supplier, scope


def grant(db, user_id, org, role, unit=None, site=None):
    membership = Membership(
        user_id=user_id,
        organization_id=org.id,
        buying_unit_id=unit.id if unit else None,
        site_id=site.id if site else None,
        role=role,
    )
    db.add(membership)
    db.commit()
    return membership


def cleanup(db):
    from app.models import DemandConsolidation, DemandConsolidationMember, DemandLine, DemandSplit, ItemOrService
    db.rollback()
    org_ids = select(Organization.id).where(Organization.code.like("ORG-%"))
    db.execute(delete(DemandSplit).where(DemandSplit.organization_id.in_(org_ids)))
    db.execute(delete(DemandConsolidationMember).where(DemandConsolidationMember.consolidation_id.in_(select(DemandConsolidation.id).where(DemandConsolidation.organization_id.in_(org_ids)))))
    db.execute(delete(DemandConsolidation).where(DemandConsolidation.organization_id.in_(org_ids)))
    db.execute(delete(DemandLine).where(DemandLine.organization_id.in_(org_ids)))
    db.execute(delete(ItemOrService).where(ItemOrService.organization_id.in_(org_ids)))
    supplier_ids = select(Supplier.id).where(Supplier.organization_id.in_(org_ids))
    scope_ids = select(SupplierScopeStatus.id).where(
        SupplierScopeStatus.supplier_id.in_(supplier_ids)
    )
    db.execute(delete(QualificationEvidence).where(
        QualificationEvidence.supplier_id.in_(supplier_ids)
    ))
    db.execute(delete(SupplierScopeStatus).where(
        SupplierScopeStatus.supplier_id.in_(supplier_ids)
    ))
    db.execute(delete(AuditLog).where(AuditLog.actor_id.like("http-test-%")))
    db.execute(delete(RecordVersion).where(
        RecordVersion.changed_by.like("http-test-%")
    ))
    db.execute(delete(Membership).where(
        Membership.organization_id.in_(org_ids)
    ))
    db.execute(delete(Supplier).where(Supplier.organization_id.in_(org_ids)))
    db.execute(delete(Category).where(Category.organization_id.in_(org_ids)))
    db.execute(delete(Site).where(Site.organization_id.in_(org_ids)))
    db.execute(delete(BuyingUnit).where(BuyingUnit.organization_id.in_(org_ids)))
    db.execute(delete(Organization).where(Organization.code.like("ORG-%")))
    db.commit()


@pytest.fixture(autouse=True)
def isolate_database(db):
    cleanup(db)
    yield
    cleanup(db)


def test_authorized_document_upload_download_and_audit(client, db):
    suffix = uuid.uuid4().hex[:8]
    org, unit, site, category, supplier, scope = create_org_fixture(db, suffix)
    user_id = f"http-test-{suffix}"
    grant(db, user_id, org, "procurement_officer", unit, site)
    headers = {"Authorization": f"Bearer {token(user_id)}"}

    upload = client.post(
        f"/api/v1/suppliers/{supplier.id}/scopes/{scope.id}/documents",
        headers=headers,
        files={"file": ("qualification.txt", b"qualification evidence", "text/plain")},
    )
    assert upload.status_code == 200
    document_id = upload.json()["document_id"]

    download = client.get(
        f"/api/v1/suppliers/{supplier.id}/scopes/{scope.id}/documents/{document_id}",
        headers=headers,
    )
    assert download.status_code == 200
    assert download.content == b"qualification evidence"

    audit_actions = db.scalars(
        __import__("sqlalchemy").select(AuditLog).where(
            AuditLog.actor_id == user_id
        )
    ).all()
    assert {row.action for row in audit_actions} >= {
        "document.uploaded",
        "document.downloaded",
    }


def test_unauthorized_document_access_is_denied_and_audited(client, db):
    suffix = uuid.uuid4().hex[:8]
    org, unit, site, category, supplier, scope = create_org_fixture(db, suffix)
    authorized = f"http-test-authorized-{suffix}"
    unauthorized = f"http-test-unauthorized-{suffix}"
    grant(db, authorized, org, "procurement_officer", unit, site)
    grant(db, unauthorized, org, "master_data_steward", unit, site)

    upload = client.post(
        f"/api/v1/suppliers/{supplier.id}/scopes/{scope.id}/documents",
        headers={"Authorization": f"Bearer {token(authorized)}"},
        files={"file": ("qualification.txt", b"private", "text/plain")},
    )
    assert upload.status_code == 200

    denied = client.get(
        f"/api/v1/suppliers/{supplier.id}/scopes/{scope.id}/documents/{upload.json()['document_id']}",
        headers={"Authorization": f"Bearer {token(unauthorized)}"},
    )
    assert denied.status_code == 403

    audit = db.scalar(
        __import__("sqlalchemy").select(AuditLog).where(
            AuditLog.actor_id == unauthorized,
            AuditLog.action == "document.access_denied",
        )
    )
    assert audit is not None


def test_cross_organization_supplier_scope_and_document_isolation(client, db):
    suffix_a = uuid.uuid4().hex[:8]
    suffix_b = uuid.uuid4().hex[:8]
    org_a, unit_a, site_a, category_a, supplier_a, scope_a = create_org_fixture(db, suffix_a)
    org_b, unit_b, site_b, category_b, supplier_b, scope_b = create_org_fixture(db, suffix_b)

    user_a = f"http-test-user-a-{suffix_a}"
    grant(db, user_a, org_a, "procurement_manager", unit_a, site_a)
    headers = {"Authorization": f"Bearer {token(user_a)}"}

    suppliers = client.get(
        f"/api/v1/organizations/{org_b.id}/suppliers",
        headers=headers,
    )
    assert suppliers.status_code == 403

    scope_attempt = client.post(
        f"/api/v1/suppliers/{supplier_b.id}/scopes",
        headers=headers,
        json={
            "category_id": str(category_b.id),
            "site_id": str(site_b.id),
            "status": "pending",
            "rule_version": "1.0",
            "authorized_by": "spoofed",
        },
    )
    assert scope_attempt.status_code == 403

    document_attempt = client.get(
        f"/api/v1/suppliers/{supplier_b.id}/scopes/{scope_b.id}/documents/{uuid.uuid4()}",
        headers=headers,
    )
    assert document_attempt.status_code == 403


def test_organization_list_is_limited_to_authenticated_memberships(client, db):
    suffix_a = uuid.uuid4().hex[:8]
    suffix_b = uuid.uuid4().hex[:8]
    org_a, unit_a, site_a, category_a, supplier_a, scope_a = create_org_fixture(db, suffix_a)
    org_b, unit_b, site_b, category_b, supplier_b, scope_b = create_org_fixture(db, suffix_b)
    user_id = f"http-test-org-list-{suffix_a}"
    grant(db, user_id, org_a, "read_only_user", unit_a, site_a)

    response = client.get(
        "/api/v1/organizations",
        headers={"Authorization": f"Bearer {token(user_id)}"},
    )

    assert response.status_code == 200
    organization_ids = {row["id"] for row in response.json()}
    assert str(org_a.id) in organization_ids
    assert str(org_b.id) not in organization_ids


def test_category_mutation_creates_audit_and_history_in_same_commit(client, db):
    suffix = uuid.uuid4().hex[:8]
    org, unit, site, category, supplier, scope = create_org_fixture(db, suffix)
    user_id = f"http-test-category-{suffix}"
    grant(db, user_id, org, "master_data_steward")
    headers = {"Authorization": f"Bearer {token(user_id)}"}

    update = client.put(
        f"/api/v1/organizations/{org.id}/categories/{category.id}",
        headers=headers,
        json={"name": "Updated category"},
    )

    assert update.status_code == 200
    audit = db.scalar(select(AuditLog).where(
        AuditLog.actor_id == user_id,
        AuditLog.action == "category.updated",
        AuditLog.entity_id == category.id,
    ))
    version = db.scalar(select(RecordVersion).where(
        RecordVersion.changed_by == user_id,
        RecordVersion.entity_type == "Category",
        RecordVersion.entity_id == category.id,
        RecordVersion.version == 2,
    ))
    assert audit is not None
    assert audit.entity_version == 2
    assert version is not None
    assert version.snapshot["name"] == "Updated category"


def test_history_authorized_and_unauthorized_access(client, db):
    suffix = uuid.uuid4().hex[:8]
    org, unit, site, category, supplier, scope = create_org_fixture(db, suffix)
    authorized = f"http-test-history-authorized-{suffix}"
    unauthorized = f"http-test-history-unauthorized-{suffix}"
    grant(db, authorized, org, "auditor")
    grant(db, unauthorized, org, "read_only_user")

    db.add(RecordVersion(
        entity_type="Category",
        entity_id=category.id,
        version=1,
        snapshot={"code": category.code, "name": "Original category",
                  "is_active": True},
        changed_by=authorized,
        reason="Regression history fixture",
    ))
    db.add(AuditLog(
        actor_id=authorized,
        actor_role="auditor",
        organization_id=org.id,
        scope_type="organization",
        scope_id=org.id,
        action="category.updated",
        entity_type="Category",
        entity_id=category.id,
        entity_version=1,
        reason="Regression history fixture",
        details={"test": True},
    ))
    db.commit()

    authorized_response = client.get(
        f"/api/v1/organizations/{org.id}/entities/Category/{category.id}/history",
        headers={"Authorization": f"Bearer {token(authorized)}"},
    )
    denied_response = client.get(
        f"/api/v1/organizations/{org.id}/entities/Category/{category.id}/history",
        headers={"Authorization": f"Bearer {token(unauthorized)}"},
    )

    assert authorized_response.status_code == 200
    assert [row["version"] for row in authorized_response.json()] == [1]
    assert authorized_response.json()[0]["snapshot"]["name"] == "Original category"
    assert denied_response.status_code == 403


# P02 CSV demand import integration tests
def _p02_csv_setup(db):
    from app.models import ItemOrService, UnitOfMeasure, Currency

    suffix = uuid.uuid4().hex[:8]
    org, unit, site, category, supplier, scope = create_org_fixture(db, suffix)
    user = f"http-test-demand-{suffix}"
    grant(db, user, org, "procurement_officer", unit=unit, site=site)

    db.merge(UnitOfMeasure(code="EA", name="Each"))
    db.merge(Currency(code="USD", name="US Dollar"))
    item = ItemOrService(
        organization_id=org.id,
        category_id=category.id,
        external_code=f"ITEM-{suffix}",
        name="Test item",
        uom_code="EA",
        currency_code="USD",
    )
    db.add(item)
    db.commit()
    return org, site, item, user


def _p02_csv_request(client, org, user, content):
    return client.post(
        f"/api/v1/organizations/{org.id}/demands/import-csv",
        headers={"Authorization": f"Bearer {token(user)}"},
        files={"file": ("demands.csv", content.encode(), "text/csv")},
    )


def test_p02_csv_imports_valid_rows(client, db):
    from app.models import DemandLine

    org, site, item, user = _p02_csv_setup(db)
    header = "sourceLineRef,sourceRevision,siteRef,itemRef,specRevision,quantity,unit,needBy\n"
    rows = (
        f"SRC-60,R1,{site.code},{item.external_code},SPEC-1,60,EA,2027-01-15\n"
        f"SRC-40,R1,{site.code},{item.external_code},SPEC-1,40,EA,2027-01-15\n"
    )
    response = _p02_csv_request(client, org, user, header + rows)

    assert response.status_code == 201, response.text
    assert response.json()["importedCount"] == 2
    assert response.json()["status"] == "Draft"
    saved = db.query(DemandLine).filter(
        DemandLine.organization_id == org.id
    ).all()
    assert len(saved) == 2
    assert {str(row.quantity) for row in saved} == {"60.000000", "40.000000"}
    assert all(row.status == "Draft" for row in saved)


def test_p02_csv_rejects_missing_columns(client, db):
    org, site, item, user = _p02_csv_setup(db)
    response = _p02_csv_request(
        client, org, user,
        "sourceLineRef,quantity\nSRC-1,10\n",
    )
    assert response.status_code == 422
    assert "requiredColumns" in response.text


def test_p02_csv_rejects_invalid_row_without_partial_import(client, db):
    from app.models import DemandLine

    org, site, item, user = _p02_csv_setup(db)
    header = "sourceLineRef,sourceRevision,siteRef,itemRef,specRevision,quantity,unit,needBy\n"
    rows = (
        f"SRC-GOOD,R1,{site.code},{item.external_code},SPEC-1,60,EA,2027-01-15\n"
        f"SRC-BAD,R1,{site.code},{item.external_code},SPEC-1,-5,EA,2027-01-15\n"
    )
    response = _p02_csv_request(client, org, user, header + rows)

    assert response.status_code == 422
    assert "no rows were saved" in response.text
    assert db.query(DemandLine).filter(
        DemandLine.organization_id == org.id
    ).count() == 0


def test_p02_csv_rejects_duplicate_source_revision_in_file(client, db):
    from app.models import DemandLine

    org, site, item, user = _p02_csv_setup(db)
    header = "sourceLineRef,sourceRevision,siteRef,itemRef,specRevision,quantity,unit,needBy\n"
    row = f"SRC-DUP,R1,{site.code},{item.external_code},SPEC-1,10,EA,2027-01-15\n"
    response = _p02_csv_request(client, org, user, header + row + row)

    assert response.status_code == 422
    assert "Duplicate source line revision" in response.text
    assert db.query(DemandLine).filter(
        DemandLine.organization_id == org.id
    ).count() == 0


def test_p02_csv_rejects_unauthenticated_upload(client, db):
    org, site, item, user = _p02_csv_setup(db)
    response = client.post(
        f"/api/v1/organizations/{org.id}/demands/import-csv",
        files={"file": ("demands.csv", b"sourceLineRef\nSRC-1\n", "text/csv")},
    )
    assert response.status_code in (401, 403)


def _p02_create_draft_demand(client, org, site, item, user, source="APPROVAL-1", quantity=10):
    header = "sourceLineRef,sourceRevision,siteRef,itemRef,specRevision,quantity,unit,needBy\n"
    row = f"{source},R1,{site.code},{item.external_code},SPEC-1,{quantity},EA,2027-01-15\n"
    response = _p02_csv_request(client, org, user, header + row)
    assert response.status_code == 201, response.text
    return response.json()["demands"][0]["id"]


def test_p02_demand_manager_can_approve_and_audit(client, db):
    from app.models import AuditLog, DemandLine

    org, site, item, officer = _p02_csv_setup(db)
    demand_id = _p02_create_draft_demand(client, org, site, item, officer)
    manager = f"manager-{uuid.uuid4().hex}"
    grant(db, manager, org, "procurement_manager")

    response = client.post(
        f"/api/v1/organizations/{org.id}/demands/{demand_id}/decision",
        headers={"Authorization": f"Bearer {token(manager)}"},
        json={"decision": "Approved", "expectedVersion": 1},
    )

    assert response.status_code == 200, response.text
    assert response.json()["status"] == "Approved"
    assert response.json()["version"] == 2
    saved = db.get(DemandLine, uuid.UUID(demand_id))
    assert saved.quantity == 10
    assert saved.decision_by == manager
    assert db.query(AuditLog).filter(
        AuditLog.entity_id == saved.id,
        AuditLog.action == "demand.approved",
    ).count() == 1


def test_p02_demand_officer_cannot_approve(client, db):
    org, site, item, officer = _p02_csv_setup(db)
    demand_id = _p02_create_draft_demand(
        client, org, site, item, officer, source="APPROVAL-2"
    )

    response = client.post(
        f"/api/v1/organizations/{org.id}/demands/{demand_id}/decision",
        headers={"Authorization": f"Bearer {token(officer)}"},
        json={"decision": "Approved", "expectedVersion": 1},
    )

    assert response.status_code == 403, response.text


def test_p02_demand_rejection_requires_reason_and_stale_decision_conflicts(client, db):
    from app.models import DemandLine

    org, site, item, officer = _p02_csv_setup(db)
    demand_id = _p02_create_draft_demand(
        client, org, site, item, officer, source="APPROVAL-3"
    )
    manager = f"manager-{uuid.uuid4().hex}"
    grant(db, manager, org, "procurement_manager")
    headers = {"Authorization": f"Bearer {token(manager)}"}
    url = f"/api/v1/organizations/{org.id}/demands/{demand_id}/decision"

    missing_reason = client.post(
        url, headers=headers,
        json={"decision": "Rejected", "expectedVersion": 1},
    )
    assert missing_reason.status_code == 422

    rejected = client.post(
        url, headers=headers,
        json={
            "decision": "Rejected",
            "expectedVersion": 1,
            "reason": "Specification requires clarification",
        },
    )
    assert rejected.status_code == 200, rejected.text
    assert rejected.json()["status"] == "Rejected"
    assert rejected.json()["version"] == 2

    stale = client.post(
        url, headers=headers,
        json={"decision": "Approved", "expectedVersion": 1},
    )
    assert stale.status_code == 409
    saved = db.get(DemandLine, uuid.UUID(demand_id))
    assert saved.status == "Rejected"


def test_p02_demand_split_prevents_overallocation_and_stale_updates(client, db):
    from app.models import DemandLine, DemandSplit

    org, site, item, officer = _p02_csv_setup(db)
    demand_id = _p02_create_draft_demand(
        client, org, site, item, officer, source="SPLIT-1"
    )

    manager = f"manager-{uuid.uuid4().hex}"
    grant(db, manager, org, "procurement_manager")
    approved = client.post(
        f"/api/v1/organizations/{org.id}/demands/{demand_id}/decision",
        headers={"Authorization": f"Bearer {token(manager)}"},
        json={"decision": "Approved", "expectedVersion": 1},
    )
    assert approved.status_code == 200, approved.text

    url = f"/api/v1/organizations/{org.id}/demands/{demand_id}/splits"
    headers = {"Authorization": f"Bearer {token(officer)}"}

    split = client.post(
        url, headers=headers,
        json={
            "expectedVersion": 2,
            "splits": [{"siteRef": site.code, "quantity": 6}],
        },
    )
    assert split.status_code in (200, 201), split.text

    saved = db.get(DemandLine, uuid.UUID(demand_id))
    assert saved.allocated_quantity == 6
    assert db.query(DemandSplit).filter(
        DemandSplit.source_demand_id == saved.id
    ).count() == 1

    over_allocation = client.post(
        url, headers=headers,
        json={
            "expectedVersion": 3,
            "splits": [{"siteRef": site.code, "quantity": 5}],
        },
    )
    assert over_allocation.status_code == 409, over_allocation.text

    stale = client.post(
        url, headers=headers,
        json={
            "expectedVersion": 2,
            "splits": [{"siteRef": site.code, "quantity": 1}],
        },
    )
    assert stale.status_code == 409, stale.text

    db.refresh(saved)
    assert saved.allocated_quantity == 6
    assert saved.version == 3


def test_p02_demand_consolidation_preserves_sources_and_prevents_reuse(client, db):
    from app.models import DemandConsolidation, DemandConsolidationMember, DemandLine

    org, site, item, officer = _p02_csv_setup(db)
    manager = f"manager-{uuid.uuid4().hex}"
    grant(db, manager, org, "procurement_manager")
    manager_headers = {"Authorization": f"Bearer {token(manager)}"}
    officer_headers = {"Authorization": f"Bearer {token(officer)}"}

    ids = []
    for source, quantity in (("CONSOLIDATE-1", 60), ("CONSOLIDATE-2", 40)):
        demand_id = _p02_create_draft_demand(
            client, org, site, item, officer, source=source, quantity=quantity
        )
        approved = client.post(
            f"/api/v1/organizations/{org.id}/demands/{demand_id}/decision",
            headers=manager_headers,
            json={"decision": "Approved", "expectedVersion": 1},
        )
        assert approved.status_code == 200, approved.text
        ids.append(demand_id)

    response = client.post(
        f"/api/v1/organizations/{org.id}/demands/consolidations",
        headers=officer_headers,
        json={"sources": [
            {"demandId": ids[0], "expectedVersion": 2},
            {"demandId": ids[1], "expectedVersion": 2},
        ]},
    )
    assert response.status_code == 201, response.text
    body = response.json()
    assert body["totalQuantity"] == "100.000000"
    assert len(body["sourceDemandIds"]) == 2

    group = db.get(DemandConsolidation, uuid.UUID(body["id"]))
    assert group.total_quantity == 100
    assert db.query(DemandConsolidationMember).filter(
        DemandConsolidationMember.consolidation_id == group.id
    ).count() == 2

    members = db.query(DemandConsolidationMember).filter(
        DemandConsolidationMember.consolidation_id == group.id
    ).all()
    assert {str(member.source_demand_id) for member in members} == set(ids)
    assert [db.get(DemandLine, uuid.UUID(demand_id)).quantity for demand_id in ids] == [60, 40]

    for demand_id in ids:
        saved = db.get(DemandLine, uuid.UUID(demand_id))
        assert saved.status == "Consolidated"
        assert saved.version == 3

    reused = client.post(
        f"/api/v1/organizations/{org.id}/demands/consolidations",
        headers=officer_headers,
        json={"sources": [
            {"demandId": ids[0], "expectedVersion": 3},
            {"demandId": ids[1], "expectedVersion": 3},
        ]},
    )
    assert reused.status_code == 409, reused.text

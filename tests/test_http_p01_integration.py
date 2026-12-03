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
    db.rollback()
    org_ids = select(Organization.id).where(Organization.code.like("ORG-%"))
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

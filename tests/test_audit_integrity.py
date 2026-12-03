# Verify audit events and historical snapshots are committed together.
from uuid import uuid4
from types import SimpleNamespace
import pytest
from fastapi import HTTPException
from app.audit_api import RecordChange, record_change
from app.database import SessionLocal
from app.models import RecordVersion, AuditLog
from sqlalchemy import select


class FakeDB:
    def __init__(self, previous=None, organization_id=None):
        organization_id = organization_id or uuid4()
        self.member = SimpleNamespace(
            is_active=True, organization_id=organization_id,
            buying_unit_id=None, site_id=None,
            role="organization_administrator"
        )
        self.results = [SimpleNamespace(is_active=True), previous]
        self.added = []
        self.committed = False

    def scalars(self, query):
        return SimpleNamespace(all=lambda: [self.member])

    def scalar(self, query):
        return self.results.pop(0)

    def add_all(self, records):
        self.added.extend(records)

    def commit(self):
        self.committed = True


def payload():
    return RecordChange(
        entity_type="Supplier",
        entity_id=uuid4(),
        version=1,
        scope_type="organization",
        action="CREATE",
        reason="Automated test",
        snapshot={"name": "Test Supplier"},
    )


def test_version_and_audit_are_committed_together():
    organization_id = uuid4()
    db = FakeDB(organization_id=organization_id)
    result = record_change(organization_id, payload(), db, {"user_id": "test-user"})
    assert len(db.added) == 2
    assert db.committed
    assert result["status"] == "recorded"


def test_duplicate_version_is_rejected_without_commit():
    organization_id = uuid4()
    db = FakeDB(previous=SimpleNamespace(version=1), organization_id=organization_id)
    with pytest.raises(HTTPException) as error:
        record_change(organization_id, payload(), db, {"user_id": "test-user"})
    assert error.value.status_code == 409
    assert not db.committed
    assert not db.added


def test_postgresql_audit_and_version_commit_rolls_back_atomically():
    db = SessionLocal()
    try:
        marker = str(uuid4())
        version = RecordVersion(
            entity_type="V01RollBackProbe",
            entity_id=uuid4(),
            version=1,
            snapshot={"marker": marker},
            changed_by="v01-probe",
            reason="Actual PostgreSQL rollback validation",
        )
        audit = AuditLog(
            actor_id="v01-probe",
            actor_role="auditor",
            organization_id=uuid4(),
            scope_type="organization",
            action="V01_ROLLBACK_PROBE",
            entity_type="V01RollBackProbe",
            entity_id=uuid4(),
            entity_version=1,
            reason="Actual PostgreSQL rollback validation",
            details={"marker": marker},
        )
        db.add_all([version, audit])
        db.flush()
        db.rollback()

        assert db.scalar(select(RecordVersion).where(
            RecordVersion.snapshot["marker"].as_string() == marker
        )) is None
        assert db.scalar(select(AuditLog).where(
            AuditLog.details["marker"].as_string() == marker
        )) is None
    finally:
        db.close()

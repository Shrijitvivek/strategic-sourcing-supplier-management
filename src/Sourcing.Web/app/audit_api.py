from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel, Field
from sqlalchemy import exists, select
from sqlalchemy.orm import Session

from .auth import get_current_user, require_membership
from .database import get_db
from .models import Organization, AuditLog, RecordVersion

router = APIRouter(prefix="/api/v1", tags=["Audit and Version History"])


class RecordChange(BaseModel):
    model_config = {"extra": "forbid"}
    entity_type: str = Field(min_length=1, max_length=100)
    entity_id: UUID
    version: int = Field(ge=1)
    scope_type: str = Field(min_length=1, max_length=50)
    scope_id: UUID | None = None
    action: str = Field(min_length=1, max_length=100)
    reason: str = Field(min_length=1)
    snapshot: dict
    details: dict = Field(default_factory=dict)


# Saves the historical snapshot and audit event in the same transaction.
@router.post("/organizations/{organization_id}/record-changes")
def record_change(
    organization_id: UUID,
    payload: RecordChange,
    db: Session = Depends(get_db),
    user=Depends(get_current_user),
):
    member = require_membership(db, user, organization_id, "master_data.update")
    organization = db.scalar(select(Organization).where(
        Organization.id == organization_id,
        Organization.is_active.is_(True),
    ))
    if not organization:
        raise HTTPException(404, "Active organization not found")

    previous = db.scalar(select(RecordVersion).where(
        RecordVersion.entity_type == payload.entity_type,
        RecordVersion.entity_id == payload.entity_id,
        RecordVersion.version == payload.version,
    ))
    if previous:
        raise HTTPException(409, "This record version already exists")

    version = RecordVersion(
        entity_type=payload.entity_type,
        entity_id=payload.entity_id,
        version=payload.version,
        snapshot=payload.snapshot,
        changed_by=user["user_id"],
        reason=payload.reason,
    )
    audit = AuditLog(
        actor_id=user["user_id"],
        actor_role=member.role,
        organization_id=organization_id,
        scope_type=payload.scope_type,
        scope_id=payload.scope_id,
        action=payload.action,
        entity_type=payload.entity_type,
        entity_id=payload.entity_id,
        entity_version=payload.version,
        reason=payload.reason,
        details=payload.details,
    )

    # Both records commit together so an audit event cannot lack its snapshot.
    db.add_all([version, audit])
    try:
        db.commit()
    except Exception:
        db.rollback()
        raise
    return {
        "version_id": str(version.id),
        "audit_id": str(audit.id),
        "entity_type": payload.entity_type,
        "entity_id": str(payload.entity_id),
        "version": payload.version,
        "status": "recorded",
    }


# Returns preserved snapshots for one entity in version order.
@router.get("/organizations/{organization_id}/entities/{entity_type}/{entity_id}/history")
def get_history(
    organization_id: UUID,
    entity_type: str,
    entity_id: UUID,
    user=Depends(get_current_user),
    db: Session = Depends(get_db),
):
    require_membership(db, user, organization_id, "audit.read")
    audit_exists = exists().where(
        AuditLog.organization_id == organization_id,
        AuditLog.entity_type == RecordVersion.entity_type,
        AuditLog.entity_id == RecordVersion.entity_id,
        AuditLog.entity_version == RecordVersion.version,
    )
    records = db.scalars(
        select(RecordVersion)
        .where(
            audit_exists,
            RecordVersion.entity_type == entity_type,
            RecordVersion.entity_id == entity_id,
        )
        .order_by(RecordVersion.version)
    ).all()

    return [
        {
            "version": x.version,
            "snapshot": x.snapshot,
            "changed_by": x.changed_by,
            "reason": x.reason,
            "created_at": x.created_at.isoformat(),
        }
        for x in records
    ]


# Returns audit events belonging only to the requested organization.
@router.get("/organizations/{organization_id}/audit-logs")
def get_audit_logs(
    organization_id: UUID,
    user=Depends(get_current_user),
    db: Session = Depends(get_db),
):
    require_membership(db, user, organization_id, "audit.read")
    records = db.scalars(
        select(AuditLog)
        .where(AuditLog.organization_id == organization_id)
        .order_by(AuditLog.occurred_at.desc())
    ).all()

    return [
        {
            "actor_id": x.actor_id,
            "actor_role": x.actor_role,
            "action": x.action,
            "entity_type": x.entity_type,
            "entity_id": str(x.entity_id),
            "entity_version": x.entity_version,
            "reason": x.reason,
            "details": x.details,
            "occurred_at": x.occurred_at.isoformat(),
        }
        for x in records
    ]

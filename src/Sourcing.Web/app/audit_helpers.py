from .models import AuditLog, RecordVersion


def record_mutation(
    db,
    *,
    user_id: str,
    actor_role: str,
    organization_id,
    scope_type: str,
    scope_id,
    action: str,
    entity_type: str,
    entity_id,
    entity_version: int,
    reason: str,
    snapshot: dict,
    details: dict | None = None,
):
    db.add_all([
        RecordVersion(
            entity_type=entity_type,
            entity_id=entity_id,
            version=entity_version,
            snapshot=snapshot,
            changed_by=user_id,
            reason=reason,
        ),
        AuditLog(
            actor_id=user_id,
            actor_role=actor_role,
            organization_id=organization_id,
            scope_type=scope_type,
            scope_id=scope_id,
            action=action,
            entity_type=entity_type,
            entity_id=entity_id,
            entity_version=entity_version,
            reason=reason,
            details=details or {},
        ),
    ])

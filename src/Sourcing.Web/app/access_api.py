from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel, Field
from sqlalchemy import select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from .auth import get_current_user, require_membership
from .database import get_db
from .models import Membership, Organization, BuyingUnit, Site
from .permissions import has_scoped_permission
from .audit_helpers import record_mutation

router = APIRouter(prefix="/api/v1", tags=["Access Control"])

ALLOWED_ROLES = {"organization_administrator", "procurement_manager", "procurement_officer", "master_data_steward", "auditor", "read_only_user"}


class MembershipCreate(BaseModel):
    model_config = {"extra": "forbid"}
    target_user_id: str = Field(min_length=1, max_length=200)
    role: str
    buying_unit_id: UUID | None = None
    site_id: UUID | None = None


# Assigns a role to a user within an explicitly validated organization scope.
@router.post("/organizations/{organization_id}/memberships")
def create_membership(
    organization_id: UUID,
    payload: MembershipCreate,
    user=Depends(get_current_user),
    db: Session = Depends(get_db),
):
    member = require_membership(db, user, organization_id, "membership.create")
    role = payload.role.lower()
    if role not in ALLOWED_ROLES:
        raise HTTPException(422, "Unsupported role")

    organization = db.scalar(select(Organization).where(
        Organization.id == organization_id,
        Organization.is_active.is_(True),
    ))
    if not organization:
        raise HTTPException(404, "Active organization not found")

    if payload.buying_unit_id:
        unit = db.scalar(select(BuyingUnit).where(
            BuyingUnit.id == payload.buying_unit_id,
            BuyingUnit.organization_id == organization_id,
            BuyingUnit.is_active.is_(True),
        ))
        if not unit:
            raise HTTPException(404, "Buying unit not found in organization")

    if payload.site_id:
        site = db.scalar(select(Site).where(
            Site.id == payload.site_id,
            Site.organization_id == organization_id,
            Site.is_active.is_(True),
        ))
        if not site:
            raise HTTPException(404, "Site not found in organization")
        if payload.buying_unit_id and site.buying_unit_id != payload.buying_unit_id:
            raise HTTPException(403, "Site belongs to another buying unit")

    membership = Membership(
        user_id=payload.target_user_id,
        organization_id=organization_id,
        buying_unit_id=payload.buying_unit_id,
        site_id=payload.site_id,
        role=role,
    )
    db.add(membership)
    db.flush()
    record_mutation(
        db, user_id=user["user_id"], actor_role=member.role,
        organization_id=organization_id, scope_type="organization",
        scope_id=organization_id, action="membership.created",
        entity_type="Membership", entity_id=membership.id,
        entity_version=1, reason="Membership created",
        snapshot={"target_user_id": membership.user_id,
                  "role": membership.role,
                  "buying_unit_id": str(membership.buying_unit_id) if membership.buying_unit_id else None,
                  "site_id": str(membership.site_id) if membership.site_id else None,
                  "is_active": membership.is_active},
    )
    try:
        db.commit()
    except IntegrityError:
        db.rollback()
        raise HTTPException(409, "Membership already exists for this scope")

    db.refresh(membership)
    return {
        "id": str(membership.id),
        "user_id": membership.user_id,
        "organization_id": str(membership.organization_id),
        "buying_unit_id": str(membership.buying_unit_id) if membership.buying_unit_id else None,
        "site_id": str(membership.site_id) if membership.site_id else None,
        "role": membership.role,
    }


# Lists memberships only inside the requested organization.
@router.get("/organizations/{organization_id}/memberships")
def list_memberships(
    organization_id: UUID,
    user=Depends(get_current_user),
    db: Session = Depends(get_db),
):
    require_membership(db, user, organization_id, "membership.read")
    records = db.scalars(select(Membership).where(
        Membership.organization_id == organization_id,
        Membership.is_active.is_(True),
    )).all()
    return [
        {
            "id": str(x.id),
            "user_id": x.user_id,
            "buying_unit_id": str(x.buying_unit_id) if x.buying_unit_id else None,
            "site_id": str(x.site_id) if x.site_id else None,
            "role": x.role,
        }
        for x in records
    ]


# Checks whether a user has a role at the requested organization and scope.
@router.get("/organizations/{organization_id}/access-check")
def check_access(
    organization_id: UUID,
    permission: str | None = None,
    buying_unit_id: UUID | None = None,
    site_id: UUID | None = None,
    db: Session = Depends(get_db),
    user=Depends(get_current_user),
):
    if permission is None:
        raise HTTPException(422, "Permission required")
    # Validate requested scopes against active records in this organization.
    if buying_unit_id is not None:
        unit = db.scalar(select(BuyingUnit).where(
            BuyingUnit.id == buying_unit_id,
            BuyingUnit.organization_id == organization_id,
            BuyingUnit.is_active.is_(True),
        ))
        if not unit:
            return {"allowed": False}

    if site_id is not None:
        site = db.scalar(select(Site).where(
            Site.id == site_id,
            Site.organization_id == organization_id,
            Site.is_active.is_(True),
        ))
        if not site:
            return {"allowed": False}
        if buying_unit_id is not None and site.buying_unit_id != buying_unit_id:
            return {"allowed": False}
        buying_unit_id = site.buying_unit_id

    # Grant only permissions present in the stored role and matching scope.
    memberships = db.scalars(select(Membership).where(
        Membership.user_id == user["user_id"],
        Membership.organization_id == organization_id,
        Membership.is_active.is_(True),
    )).all()

    allowed = any(
        has_scoped_permission(
            member, permission, organization_id,
            buying_unit_id, site_id
        )
        for member in memberships
    )
    return {"allowed": allowed}


# Revokes a membership without deleting its historical record.
@router.delete("/organizations/{organization_id}/memberships/{membership_id}")
def revoke_membership(
    organization_id: UUID,
    membership_id: UUID,
    db: Session = Depends(get_db),
    user=Depends(get_current_user),
):
    member = require_membership(db, user, organization_id, "membership.deactivate")
    membership = db.scalar(select(Membership).where(
        Membership.id == membership_id,
        Membership.organization_id == organization_id,
        Membership.is_active.is_(True),
    ))
    if not membership:
        raise HTTPException(404, "Active membership not found")

    membership.is_active = False
    membership.version = getattr(membership, "version", 1) + 1
    record_mutation(
        db, user_id=user["user_id"], actor_role=member.role,
        organization_id=organization_id, scope_type="organization",
        scope_id=organization_id, action="membership.revoked",
        entity_type="Membership", entity_id=membership.id,
        entity_version=membership.version, reason="Membership revoked",
        snapshot={"target_user_id": membership.user_id,
                  "role": membership.role,
                  "buying_unit_id": str(membership.buying_unit_id) if membership.buying_unit_id else None,
                  "site_id": str(membership.site_id) if membership.site_id else None,
                  "is_active": membership.is_active},
    )
    db.commit()
    return {"status": "revoked", "membership_id": str(membership.id)}

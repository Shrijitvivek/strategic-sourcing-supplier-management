from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel, Field
from sqlalchemy import select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from .auth import get_current_user, require_membership
from .database import get_db
from .models import Organization, BuyingUnit, Site, Membership
from .permissions import has_permission
from .audit_helpers import record_mutation

# Keeps organization, buying-unit and site management under one API group.
router = APIRouter(prefix="/api/v1", tags=["Organization Management"])


# Defines the fields accepted when creating an organization.
class OrganizationCreate(BaseModel):
    code: str = Field(min_length=1, max_length=80)
    name: str = Field(min_length=1, max_length=200)


# Defines the fields accepted when creating a buying unit.
class BuyingUnitCreate(BaseModel):
    code: str = Field(min_length=1, max_length=80)
    name: str = Field(min_length=1, max_length=200)


# Defines the fields accepted when creating a site.
class SiteCreate(BaseModel):
    code: str = Field(min_length=1, max_length=80)
    name: str = Field(min_length=1, max_length=200)
    address: str | None = None


# Creates an organization and rejects duplicate organization codes.
@router.post("/organizations")
def create_organization(
    payload: OrganizationCreate,
    user=Depends(get_current_user),
    db: Session = Depends(get_db),
):
    # Organization creation is a privileged platform action; no organization is
    # available to scope-check until it is created.
    memberships = db.scalars(select(Membership).where(
        Membership.user_id == user["user_id"],
        Membership.is_active.is_(True),
    )).all()
    creator_membership = next((
        m for m in memberships
        if m.role == "organization_administrator"
        and has_permission(m.role, "organization.create")
    ), None)
    if creator_membership is None:
        raise HTTPException(403, "Permission denied")
    item = Organization(code=payload.code, name=payload.name)
    db.add(item)
    db.flush()
    record_mutation(
        db, user_id=user["user_id"], actor_role=creator_membership.role,
        organization_id=item.id, scope_type="organization",
        scope_id=item.id, action="organization.created",
        entity_type="Organization", entity_id=item.id,
        entity_version=1, reason="Organization created",
        snapshot={"code": item.code, "name": item.name,
                  "is_active": item.is_active},
    )
    try:
        db.commit()
    except IntegrityError:
        db.rollback()
        raise HTTPException(409, "Organization code already exists")
    db.refresh(item)
    return {"id": str(item.id), "code": item.code, "name": item.name}


# Lists active organizations without exposing inactive records.
@router.get("/organizations")
def list_organizations(
    user=Depends(get_current_user),
    db: Session = Depends(get_db),
):
    if not user:
        raise HTTPException(401, "Bearer token required")
    memberships = db.scalars(select(Membership).where(
        Membership.user_id == user["user_id"],
        Membership.is_active.is_(True),
    ).order_by(Membership.organization_id)).all()
    organization_ids = {m.organization_id for m in memberships}
    if not organization_ids:
        return []
    records = db.scalars(
        select(Organization).where(
            Organization.id.in_(organization_ids),
            Organization.is_active.is_(True),
        ).order_by(Organization.code)
    ).all()
    return [
        {"id": str(x.id), "code": x.code, "name": x.name, "version": x.version}
        for x in records
    ]


# Creates a buying unit only inside an existing active organization.
@router.post("/organizations/{organization_id}/buying-units")
def create_buying_unit(
    organization_id: UUID, payload: BuyingUnitCreate,
    user=Depends(get_current_user),
    db: Session = Depends(get_db)
):
    member = require_membership(db, user, organization_id, "buying_unit.create")
    organization = db.scalar(select(Organization).where(Organization.id == organization_id, Organization.is_active.is_(True)))
    if not organization or not organization.is_active:
        raise HTTPException(404, "Active organization not found")

    item = BuyingUnit(
        organization_id=organization_id,
        code=payload.code,
        name=payload.name,
    )
    db.add(item)
    db.flush()
    record_mutation(
        db, user_id=user["user_id"], actor_role=member.role,
        organization_id=organization_id, scope_type="organization",
        scope_id=organization_id, action="buying_unit.created",
        entity_type="BuyingUnit", entity_id=item.id,
        entity_version=1, reason="Buying unit created",
        snapshot={"organization_id": str(organization_id),
                  "code": item.code, "name": item.name,
                  "is_active": item.is_active},
    )
    try:
        db.commit()
    except IntegrityError:
        db.rollback()
        raise HTTPException(409, "Buying unit code already exists in this organization")
    db.refresh(item)
    return {
        "id": str(item.id), "organization_id": str(item.organization_id),
        "code": item.code, "name": item.name
    }


# Lists only active buying units belonging to the requested organization.
@router.get("/organizations/{organization_id}/buying-units")
def list_buying_units(
    organization_id: UUID,
    user=Depends(get_current_user),
    db: Session = Depends(get_db),
):
    require_membership(db, user, organization_id, "buying_unit.read")
    records = db.scalars(
        select(BuyingUnit).where(
            BuyingUnit.organization_id == organization_id,
            BuyingUnit.is_active.is_(True)
        ).order_by(BuyingUnit.code)
    ).all()
    return [
        {"id": str(x.id), "code": x.code, "name": x.name, "version": x.version}
        for x in records
    ]


# Creates a site only when its buying unit belongs to the same organization.
@router.post("/organizations/{organization_id}/buying-units/{buying_unit_id}/sites")
def create_site(
    organization_id: UUID, buying_unit_id: UUID, payload: SiteCreate,
    user=Depends(get_current_user),
    db: Session = Depends(get_db)
):
    member = require_membership(db, user, organization_id, "site.create", buying_unit_id)
    organization = db.scalar(select(Organization).where(Organization.id == organization_id, Organization.is_active.is_(True)))
    buying_unit = db.get(BuyingUnit, buying_unit_id)

    if not organization or not organization.is_active:
        raise HTTPException(404, "Active organization not found")
    if not buying_unit or not buying_unit.is_active:
        raise HTTPException(404, "Active buying unit not found")
    if buying_unit.organization_id != organization_id:
        raise HTTPException(403, "Buying unit belongs to another organization")

    item = Site(
        organization_id=organization_id,
        buying_unit_id=buying_unit_id,
        code=payload.code,
        name=payload.name,
        address=payload.address,
    )
    db.add(item)
    db.flush()
    record_mutation(
        db, user_id=user["user_id"], actor_role=member.role,
        organization_id=organization_id, scope_type="site",
        scope_id=item.id, action="site.created",
        entity_type="Site", entity_id=item.id,
        entity_version=1, reason="Site created",
        snapshot={"organization_id": str(organization_id),
                  "buying_unit_id": str(buying_unit_id),
                  "code": item.code, "name": item.name,
                  "address": item.address, "is_active": item.is_active},
    )
    try:
        db.commit()
    except IntegrityError:
        db.rollback()
        raise HTTPException(409, "Site code already exists in this buying unit")
    db.refresh(item)
    return {
        "id": str(item.id), "organization_id": str(item.organization_id),
        "buying_unit_id": str(item.buying_unit_id),
        "code": item.code, "name": item.name, "address": item.address
    }


# Lists active sites scoped to both the organization and buying unit.
@router.get("/organizations/{organization_id}/buying-units/{buying_unit_id}/sites")
def list_sites(
    organization_id: UUID, buying_unit_id: UUID,
    user=Depends(get_current_user), db: Session = Depends(get_db)
):
    require_membership(db, user, organization_id, "site.read", buying_unit_id)
    buying_unit = db.get(BuyingUnit, buying_unit_id)
    if not buying_unit or not buying_unit.is_active:
        raise HTTPException(404, "Active buying unit not found")
    if buying_unit.organization_id != organization_id:
        raise HTTPException(403, "Buying unit belongs to another organization")

    records = db.scalars(
        select(Site).where(
            Site.organization_id == organization_id,
            Site.buying_unit_id == buying_unit_id,
            Site.is_active.is_(True)
        ).order_by(Site.code)
    ).all()
    return [
        {
            "id": str(x.id), "code": x.code, "name": x.name,
            "address": x.address, "version": x.version
        }
        for x in records
    ]

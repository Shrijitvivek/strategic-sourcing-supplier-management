from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel, Field
from sqlalchemy import select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from .database import get_db
from .models import Organization, BuyingUnit, Site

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
def create_organization(payload: OrganizationCreate, db: Session = Depends(get_db)):
    item = Organization(code=payload.code, name=payload.name)
    db.add(item)
    try:
        db.commit()
    except IntegrityError:
        db.rollback()
        raise HTTPException(409, "Organization code already exists")
    db.refresh(item)
    return {"id": str(item.id), "code": item.code, "name": item.name}


# Lists active organizations without exposing inactive records.
@router.get("/organizations")
def list_organizations(db: Session = Depends(get_db)):
    records = db.scalars(
        select(Organization).where(Organization.is_active.is_(True))
        .order_by(Organization.code)
    ).all()
    return [
        {"id": str(x.id), "code": x.code, "name": x.name, "version": x.version}
        for x in records
    ]


# Creates a buying unit only inside an existing active organization.
@router.post("/organizations/{organization_id}/buying-units")
def create_buying_unit(
    organization_id: UUID, payload: BuyingUnitCreate,
    db: Session = Depends(get_db)
):
    organization = db.scalar(select(Organization).where(Organization.id == organization_id, Organization.is_active.is_(True)))
    if not organization or not organization.is_active:
        raise HTTPException(404, "Active organization not found")

    item = BuyingUnit(
        organization_id=organization_id,
        code=payload.code,
        name=payload.name,
    )
    db.add(item)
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
def list_buying_units(organization_id: UUID, db: Session = Depends(get_db)):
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
    db: Session = Depends(get_db)
):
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
    organization_id: UUID, buying_unit_id: UUID, db: Session = Depends(get_db)
):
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

# Organization-scoped item and service master data endpoints.
from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel, Field
from sqlalchemy import select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from .auth import get_current_user, require_membership
from .database import get_db
from .models import (
    Category, Currency, ItemOrService, Organization, UnitOfMeasure
)
from .audit_helpers import record_mutation

router = APIRouter(
    prefix="/api/v1/organizations/{organization_id}/items-services",
    tags=["Item and Service Master Data"],
)


class ItemCreate(BaseModel):
    # Validate required identifiers and descriptive fields.
    category_id: UUID
    external_code: str = Field(min_length=1, max_length=100)
    name: str = Field(min_length=1, max_length=250)
    description: str | None = None
    uom_code: str = Field(min_length=1, max_length=30)
    currency_code: str = Field(min_length=3, max_length=3)


@router.post("")
def create_item(
    organization_id: UUID,
    payload: ItemCreate,
    user=Depends(get_current_user),
    db: Session = Depends(get_db),
):
    member = require_membership(db, user, organization_id, "master_data.create")
    # Ensure the category belongs to this organization.
    if db.get(Organization, organization_id) is None:
        raise HTTPException(404, "Organization not found")

    category = db.scalar(select(Category).where(
        Category.id == payload.category_id,
        Category.organization_id == organization_id,
    ))
    if category is None:
        raise HTTPException(400, "Category does not belong to this organization")

    # New items must use active reference records.
    uom = db.get(UnitOfMeasure, payload.uom_code.upper())
    currency = db.get(Currency, payload.currency_code.upper())

    if uom is None or not uom.is_active:
        raise HTTPException(400, "Active unit of measure not found")
    if currency is None or not currency.is_active:
        raise HTTPException(400, "Active currency not found")

    item = ItemOrService(
        organization_id=organization_id,
        category_id=payload.category_id,
        external_code=payload.external_code.strip(),
        name=payload.name.strip(),
        description=payload.description,
        uom_code=uom.code,
        currency_code=currency.code,
    )
    db.add(item)
    db.flush()
    record_mutation(
        db, user_id=user["user_id"], actor_role=member.role,
        organization_id=organization_id, scope_type="organization",
        scope_id=organization_id, action="item.created",
        entity_type="ItemOrService", entity_id=item.id,
        entity_version=1, reason="Item or service created",
        snapshot={"category_id": str(item.category_id),
                  "external_code": item.external_code, "name": item.name,
                  "description": item.description, "uom_code": item.uom_code,
                  "currency_code": item.currency_code,
                  "is_active": item.is_active},
    )

    try:
        db.commit()
        db.refresh(item)
    except IntegrityError:
        db.rollback()
        raise HTTPException(409, "External item code already exists in this organization")

    return {
        "id": str(item.id),
        "organization_id": str(item.organization_id),
        "category_id": str(item.category_id),
        "external_code": item.external_code,
        "name": item.name,
        "description": item.description,
        "uom_code": item.uom_code,
        "currency_code": item.currency_code,
    }


@router.get("")
def list_items(organization_id: UUID, user=Depends(get_current_user),
               db: Session = Depends(get_db)):
    require_membership(db, user, organization_id, "master_data.read")
    # Filter every query by organization to prevent cross-organization exposure.
    if db.get(Organization, organization_id) is None:
        raise HTTPException(404, "Organization not found")

    records = db.scalars(
        select(ItemOrService)
        .where(ItemOrService.organization_id == organization_id)
        .order_by(ItemOrService.external_code)
    ).all()

    return [
        {
            "id": str(item.id),
            "organization_id": str(item.organization_id),
            "category_id": str(item.category_id),
            "external_code": item.external_code,
            "name": item.name,
            "description": item.description,
            "uom_code": item.uom_code,
            "currency_code": item.currency_code,
        }
        for item in records
    ]

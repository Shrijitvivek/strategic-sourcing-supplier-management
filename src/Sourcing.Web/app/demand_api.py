from datetime import date
from decimal import Decimal
from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel, ConfigDict, Field
from sqlalchemy import select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from .auth import get_current_user, require_membership
from .database import get_db
from .models import (
    Category, DemandLine, ItemOrService, Organization, Site, UnitOfMeasure
)
from .audit_helpers import record_mutation

router = APIRouter(
    prefix="/api/v1/organizations/{organization_id}/demands",
    tags=["Demand Intake"],
)


class ManualDemandCreate(BaseModel):
    model_config = ConfigDict(populate_by_name=True)

    source_line_ref: str = Field(alias="sourceLineRef", min_length=1, max_length=160)
    source_revision: str = Field(alias="sourceRevision", min_length=1, max_length=80)
    site_ref: str = Field(alias="siteRef", min_length=1, max_length=80)
    item_ref: str = Field(alias="itemRef", min_length=1, max_length=100)
    spec_revision: str = Field(alias="specRevision", min_length=1, max_length=80)
    quantity: Decimal = Field(gt=0, max_digits=18, decimal_places=6)
    unit: str = Field(min_length=1, max_length=30)
    need_by: date = Field(alias="needBy")


@router.post("", status_code=201)
def create_manual_demand(
    organization_id: UUID,
    payload: ManualDemandCreate,
    user=Depends(get_current_user),
    db: Session = Depends(get_db),
):
    if db.get(Organization, organization_id) is None:
        raise HTTPException(404, "Organization not found")

    site = db.scalar(select(Site).where(
        Site.organization_id == organization_id,
        Site.code == payload.site_ref.strip(),
        Site.is_active.is_(True),
    ))
    if site is None:
        raise HTTPException(400, "Active site not found in this organization")

    member = require_membership(
        db, user, organization_id, "procurement.create",
        buying_unit_id=site.buying_unit_id, site_id=site.id,
    )

    item = db.scalar(select(ItemOrService).where(
        ItemOrService.organization_id == organization_id,
        ItemOrService.external_code == payload.item_ref.strip(),
        ItemOrService.is_active.is_(True),
    ))
    if item is None:
        raise HTTPException(400, "Active item or service not found in this organization")

    unit = db.get(UnitOfMeasure, payload.unit.strip().upper())
    if unit is None or not unit.is_active:
        raise HTTPException(400, "Active unit of measure not found")
    if item.uom_code != unit.code:
        raise HTTPException(400, "Demand unit does not match the item's approved unit")

    demand = DemandLine(
        organization_id=organization_id,
        site_id=site.id,
        item_id=item.id,
        source_line_ref=payload.source_line_ref.strip(),
        source_revision=payload.source_revision.strip(),
        spec_revision=payload.spec_revision.strip(),
        quantity=payload.quantity,
        unit_code=unit.code,
        need_by=payload.need_by,
        requested_by=user["user_id"],
        status="Draft",
    )
    db.add(demand)

    try:
        db.flush()
        snapshot = {
            "id": str(demand.id),
            "organization_id": str(organization_id),
            "source_line_ref": demand.source_line_ref,
            "source_revision": demand.source_revision,
            "site_id": str(site.id),
            "site_ref": site.code,
            "item_id": str(item.id),
            "item_ref": item.external_code,
            "spec_revision": demand.spec_revision,
            "quantity": str(demand.quantity),
            "unit": demand.unit_code,
            "need_by": demand.need_by.isoformat(),
            "requested_by": demand.requested_by,
            "status": demand.status,
        }
        record_mutation(
            db,
            user_id=user["user_id"],
            actor_role=member.role,
            organization_id=organization_id,
            scope_type="site",
            scope_id=site.id,
            action="demand.created",
            entity_type="DemandLine",
            entity_id=demand.id,
            entity_version=1,
            reason="Manual demand intake",
            snapshot=snapshot,
        )
        db.commit()
        db.refresh(demand)
    except IntegrityError:
        db.rollback()
        raise HTTPException(
            409, "This source line revision already exists in this organization"
        )

    return {
        "id": str(demand.id),
        "organizationId": str(organization_id),
        "sourceLineRef": demand.source_line_ref,
        "sourceRevision": demand.source_revision,
        "siteRef": site.code,
        "itemRef": item.external_code,
        "specRevision": demand.spec_revision,
        "quantity": str(demand.quantity),
        "unit": demand.unit_code,
        "needBy": demand.need_by.isoformat(),
        "requestedBy": demand.requested_by,
        "status": demand.status,
        "version": demand.version,
    }


@router.get("")
def list_demands(
    organization_id: UUID,
    user=Depends(get_current_user),
    db: Session = Depends(get_db),
):
    member = require_membership(db, user, organization_id, "procurement.read")
    stmt = select(DemandLine).where(
        DemandLine.organization_id == organization_id
    )
    if member.site_id:
        stmt = stmt.where(DemandLine.site_id == member.site_id)
    elif member.buying_unit_id:
        stmt = stmt.join(Site, DemandLine.site_id == Site.id).where(
            Site.buying_unit_id == member.buying_unit_id
        )
    rows = db.scalars(stmt.order_by(DemandLine.created_at.desc())).all()

    return [{
        "id": str(row.id),
        "sourceLineRef": row.source_line_ref,
        "sourceRevision": row.source_revision,
        "siteId": str(row.site_id),
        "itemId": str(row.item_id),
        "specRevision": row.spec_revision,
        "quantity": str(row.quantity),
        "unit": row.unit_code,
        "needBy": row.need_by.isoformat(),
        "status": row.status,
        "version": row.version,
    } for row in rows]

import csv
import io
from datetime import date, datetime, timezone
from decimal import Decimal
from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, File, UploadFile
from fastapi.encoders import jsonable_encoder
from pydantic import BaseModel, ConfigDict, Field, ValidationError
from sqlalchemy import select, update
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from .auth import get_current_user, require_membership
from .database import get_db
from .models import (
    Category, DemandConsolidation, DemandConsolidationMember, DemandLine, DemandSplit, ItemOrService, Organization, Site, UnitOfMeasure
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
        "allocatedQuantity": str(row.allocated_quantity or Decimal("0")),
        "remainingQuantity": str(row.quantity - (row.allocated_quantity or Decimal("0"))),
        "unit": row.unit_code,
        "needBy": row.need_by.isoformat(),
        "status": row.status,
        "version": row.version,
    } for row in rows]


@router.post("/import-csv", status_code=201)
async def import_demands_csv(
    organization_id: UUID,
    file: UploadFile = File(...),
    user=Depends(get_current_user),
    db: Session = Depends(get_db),
):
    if db.get(Organization, organization_id) is None:
        raise HTTPException(404, "Organization not found")

    raw = await file.read()
    if not raw or len(raw) > 5 * 1024 * 1024:
        raise HTTPException(400, "CSV must be non-empty and no larger than 5 MB")

    try:
        content = raw.decode("utf-8-sig")
        reader = csv.DictReader(io.StringIO(content))
    except (UnicodeDecodeError, csv.Error):
        raise HTTPException(400, "Invalid UTF-8 CSV file")

    required = {
        "sourceLineRef", "sourceRevision", "siteRef", "itemRef",
        "specRevision", "quantity", "unit", "needBy",
    }
    if not reader.fieldnames or not required.issubset(set(reader.fieldnames)):
        raise HTTPException(422, {
            "message": "CSV is missing required columns",
            "requiredColumns": sorted(required),
        })

    prepared = []
    seen = set()
    errors = []

    for row_number, row in enumerate(reader, start=2):
        if not row or not any((v or "").strip() for v in row.values()):
            continue
        if row_number > 502:
            errors.append({"row": row_number, "error": "Maximum 500 data rows allowed"})
            break
        try:
            payload = ManualDemandCreate.model_validate(row)
        except ValidationError as exc:
            errors.append({"row": row_number, "error": exc.errors(include_url=False)})
            continue

        key = (payload.source_line_ref.strip(), payload.source_revision.strip())
        if key in seen:
            errors.append({"row": row_number, "error": "Duplicate source line revision in CSV"})
            continue
        seen.add(key)

        site = db.scalar(select(Site).where(
            Site.organization_id == organization_id,
            Site.code == payload.site_ref.strip(),
            Site.is_active.is_(True),
        ))
        if site is None:
            errors.append({"row": row_number, "error": "Active site not found in organization"})
            continue

        try:
            member = require_membership(
                db, user, organization_id, "procurement.create",
                buying_unit_id=site.buying_unit_id, site_id=site.id,
            )
        except HTTPException as exc:
            errors.append({"row": row_number, "error": exc.detail})
            continue

        item = db.scalar(select(ItemOrService).where(
            ItemOrService.organization_id == organization_id,
            ItemOrService.external_code == payload.item_ref.strip(),
            ItemOrService.is_active.is_(True),
        ))
        if item is None:
            errors.append({"row": row_number, "error": "Active item not found in organization"})
            continue

        unit = db.get(UnitOfMeasure, payload.unit.strip().upper())
        if unit is None or not unit.is_active or item.uom_code != unit.code:
            errors.append({"row": row_number, "error": "Invalid or item-incompatible unit"})
            continue

        existing = db.scalar(select(DemandLine.id).where(
            DemandLine.organization_id == organization_id,
            DemandLine.source_line_ref == key[0],
            DemandLine.source_revision == key[1],
        ))
        if existing is not None:
            errors.append({"row": row_number, "error": "Source line revision already imported"})
            continue

        prepared.append((payload, site, item, unit, member))

    if errors:
        raise HTTPException(422, jsonable_encoder({"message": "CSV import rejected; no rows were saved", "errors": errors}))
    if not prepared:
        raise HTTPException(422, "CSV contains no valid demand rows")

    try:
        demands = []
        for payload, site, item, unit, member in prepared:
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
            demands.append((demand, site, item, member))

        db.flush()

        for demand, site, item, member in demands:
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
                reason="CSV demand import",
                snapshot={
                    "id": str(demand.id),
                    "source_line_ref": demand.source_line_ref,
                    "source_revision": demand.source_revision,
                    "site_ref": site.code,
                    "item_ref": item.external_code,
                    "spec_revision": demand.spec_revision,
                    "quantity": str(demand.quantity),
                    "unit": demand.unit_code,
                    "need_by": demand.need_by.isoformat(),
                    "status": demand.status,
                },
            )

        db.commit()
    except IntegrityError:
        db.rollback()
        raise HTTPException(409, "CSV conflicts with an existing source line revision")
    except Exception:
        db.rollback()
        raise

    return {
        "importedCount": len(demands),
        "status": "Draft",
        "demands": [
            {
                "id": str(d.id),
                "sourceLineRef": d.source_line_ref,
                "sourceRevision": d.source_revision,
                "quantity": str(d.quantity),
                "unit": d.unit_code,
                "status": d.status,
            }
            for d, _, _, _ in demands
        ],
    }


class DemandDecisionRequest(BaseModel):
    model_config = ConfigDict(populate_by_name=True)

    decision: str = Field(pattern="^(Approved|Rejected)$")
    expected_version: int = Field(alias="expectedVersion", ge=1)
    reason: str | None = Field(default=None, max_length=1000)


@router.post("/{demand_id}/decision")
def decide_demand(
    organization_id: UUID,
    demand_id: UUID,
    payload: DemandDecisionRequest,
    user=Depends(get_current_user),
    db: Session = Depends(get_db),
):
    if db.get(Organization, organization_id) is None:
        raise HTTPException(404, "Organization not found")

    demand = db.scalar(select(DemandLine).where(
        DemandLine.id == demand_id,
        DemandLine.organization_id == organization_id,
    ))
    if demand is None:
        raise HTTPException(404, "Demand not found")

    site = db.get(Site, demand.site_id)
    member = require_membership(
        db, user, organization_id, "procurement.approve",
        buying_unit_id=site.buying_unit_id, site_id=site.id,
    )

    reason = payload.reason.strip() if payload.reason else None
    if payload.decision == "Rejected" and not reason:
        raise HTTPException(422, "A reason is required when rejecting demand")

    now = datetime.now(timezone.utc)
    result = db.execute(
        update(DemandLine)
        .where(
            DemandLine.id == demand_id,
            DemandLine.organization_id == organization_id,
            DemandLine.status == "Draft",
            DemandLine.version == payload.expected_version,
        )
        .values(
            status=payload.decision,
            decision_by=user["user_id"],
            decision_at=now,
            decision_reason=reason,
            version=DemandLine.version + 1,
            updated_at=now,
        )
    )

    if result.rowcount != 1:
        db.rollback()
        raise HTTPException(
            409, "Demand was already decided or its version is stale"
        )

    db.refresh(demand)
    snapshot = {
        "id": str(demand.id),
        "source_line_ref": demand.source_line_ref,
        "source_revision": demand.source_revision,
        "site_id": str(demand.site_id),
        "item_id": str(demand.item_id),
        "spec_revision": demand.spec_revision,
        "quantity": str(demand.quantity),
        "unit": demand.unit_code,
        "need_by": demand.need_by.isoformat(),
        "status": demand.status,
        "decision_by": demand.decision_by,
        "decision_at": demand.decision_at.isoformat(),
        "decision_reason": demand.decision_reason,
        "version": demand.version,
    }
    record_mutation(
        db,
        user_id=user["user_id"],
        actor_role=member.role,
        organization_id=organization_id,
        scope_type="site",
        scope_id=site.id,
        action=f"demand.{payload.decision.lower()}",
        entity_type="DemandLine",
        entity_id=demand.id,
        entity_version=demand.version,
        reason=reason or f"Demand {payload.decision.lower()}",
        snapshot=snapshot,
    )
    db.commit()

    return {
        "id": str(demand.id),
        "status": demand.status,
        "decisionBy": demand.decision_by,
        "decisionAt": demand.decision_at.isoformat(),
        "reason": demand.decision_reason,
        "version": demand.version,
    }


class DemandSplitItem(BaseModel):
    model_config = ConfigDict(populate_by_name=True)
    site_ref: str = Field(alias="siteRef", min_length=1, max_length=80)
    quantity: Decimal = Field(gt=0, max_digits=18, decimal_places=6)


class DemandSplitRequest(BaseModel):
    model_config = ConfigDict(populate_by_name=True)
    expected_version: int = Field(alias="expectedVersion", ge=1)
    splits: list[DemandSplitItem] = Field(min_length=1, max_length=50)


@router.post("/{demand_id}/splits", status_code=201)
def split_demand(
    organization_id: UUID,
    demand_id: UUID,
    payload: DemandSplitRequest,
    user=Depends(get_current_user),
    db: Session = Depends(get_db),
):
    source = db.scalar(select(DemandLine).where(
        DemandLine.id == demand_id,
        DemandLine.organization_id == organization_id,
    ))
    if source is None:
        raise HTTPException(404, "Demand not found")
    if source.status != "Approved":
        raise HTTPException(409, "Only approved demand can be split")

    source_site = db.get(Site, source.site_id)
    member = require_membership(
        db, user, organization_id, "procurement.create",
        buying_unit_id=source_site.buying_unit_id, site_id=source_site.id,
    )

    total = sum((entry.quantity for entry in payload.splits), Decimal("0"))
    if total <= 0:
        raise HTTPException(422, "Split quantity must be positive")

    targets = []
    for entry in payload.splits:
        site = db.scalar(select(Site).where(
            Site.organization_id == organization_id,
            Site.code == entry.site_ref.strip(),
            Site.is_active.is_(True),
        ))
        if site is None:
            raise HTTPException(422, f"Active target site not found: {entry.site_ref}")
        require_membership(
            db, user, organization_id, "procurement.create",
            buying_unit_id=site.buying_unit_id, site_id=site.id,
        )
        targets.append((site, entry.quantity))

    now = datetime.now(timezone.utc)
    result = db.execute(
        update(DemandLine)
        .where(
            DemandLine.id == demand_id,
            DemandLine.organization_id == organization_id,
            DemandLine.status == "Approved",
            DemandLine.version == payload.expected_version,
            DemandLine.allocated_quantity + total <= DemandLine.quantity,
        )
        .values(
            allocated_quantity=DemandLine.allocated_quantity + total,
            version=DemandLine.version + 1,
            updated_at=now,
        )
    )
    if result.rowcount != 1:
        db.rollback()
        raise HTTPException(
            409, "Demand version is stale or split quantity exceeds the remaining balance"
        )

    db.refresh(source)
    record_mutation(
        db,
        user_id=user["user_id"],
        actor_role=member.role,
        organization_id=organization_id,
        scope_type="site",
        scope_id=source_site.id,
        action="demand.split",
        entity_type="DemandLine",
        entity_id=source.id,
        entity_version=source.version,
        reason="Demand split allocation",
        snapshot={
            "id": str(source.id),
            "quantity": str(source.quantity),
            "allocated_quantity": str(source.allocated_quantity),
            "remaining_quantity": str(source.quantity - source.allocated_quantity),
            "version": source.version,
        },
    )

    created = []
    try:
        for site, quantity in targets:
            split = DemandSplit(
                organization_id=organization_id,
                source_demand_id=source.id,
                target_site_id=site.id,
                quantity=quantity,
                created_by=user["user_id"],
            )
            db.add(split)
            db.flush()
            record_mutation(
                db,
                user_id=user["user_id"],
                actor_role=member.role,
                organization_id=organization_id,
                scope_type="site",
                scope_id=site.id,
                action="demand.split.created",
                entity_type="DemandSplit",
                entity_id=split.id,
                entity_version=1,
                reason="Demand split allocation",
                snapshot={
                    "id": str(split.id),
                    "source_demand_id": str(source.id),
                    "target_site_id": str(site.id),
                    "target_site_ref": site.code,
                    "quantity": str(quantity),
                    "unit": source.unit_code,
                    "item_id": str(source.item_id),
                    "spec_revision": source.spec_revision,
                },
            )
            created.append({
                "id": str(split.id),
                "siteRef": site.code,
                "quantity": str(quantity),
                "unit": source.unit_code,
            })
        db.commit()
    except Exception:
        db.rollback()
        raise

    return {
        "sourceDemandId": str(source.id),
        "sourceQuantity": str(source.quantity),
        "allocatedQuantity": str(source.allocated_quantity),
        "remainingQuantity": str(source.quantity - source.allocated_quantity),
        "sourceVersion": source.version,
        "splits": created,
    }


@router.get("/{demand_id}/splits")
def list_demand_splits(
    organization_id: UUID,
    demand_id: UUID,
    user=Depends(get_current_user),
    db: Session = Depends(get_db),
):
    source = db.scalar(select(DemandLine).where(
        DemandLine.id == demand_id,
        DemandLine.organization_id == organization_id,
    ))
    if source is None:
        raise HTTPException(404, "Demand not found")
    site = db.get(Site, source.site_id)
    require_membership(
        db, user, organization_id, "procurement.read",
        buying_unit_id=site.buying_unit_id, site_id=site.id,
    )
    rows = db.scalars(select(DemandSplit).where(
        DemandSplit.organization_id == organization_id,
        DemandSplit.source_demand_id == demand_id,
    ).order_by(DemandSplit.created_at)).all()
    return [{
        "id": str(row.id),
        "targetSiteId": str(row.target_site_id),
        "quantity": str(row.quantity),
        "createdBy": row.created_by,
    } for row in rows]


class DemandConsolidationSource(BaseModel):
    model_config = ConfigDict(populate_by_name=True)
    demand_id: UUID = Field(alias="demandId")
    expected_version: int = Field(alias="expectedVersion", ge=1)


class DemandConsolidationRequest(BaseModel):
    model_config = ConfigDict(populate_by_name=True)
    sources: list[DemandConsolidationSource] = Field(min_length=2, max_length=50)


@router.post("/consolidations", status_code=201)
def consolidate_demands(
    organization_id: UUID,
    payload: DemandConsolidationRequest,
    user=Depends(get_current_user),
    db: Session = Depends(get_db),
):
    ids = [entry.demand_id for entry in payload.sources]
    if len(set(ids)) != len(ids):
        raise HTTPException(422, "Duplicate demand IDs are not allowed")

    demands = list(db.scalars(select(DemandLine).where(
        DemandLine.organization_id == organization_id,
        DemandLine.id.in_(ids),
    )).all())
    if len(demands) != len(ids):
        raise HTTPException(404, "One or more demands were not found")

    by_id = {d.id: d for d in demands}
    ordered = [by_id[entry.demand_id] for entry in payload.sources]
    first = ordered[0]

    match_fields = ("site_id", "item_id", "spec_revision", "unit_code", "need_by")
    if any(any(getattr(d, field) != getattr(first, field) for field in match_fields) for d in ordered[1:]):
        raise HTTPException(422, "Demands must match site, item, specification, unit and need-by date")

    remaining = {}
    for entry, demand in zip(payload.sources, ordered):
        if demand.status != "Approved" or demand.version != entry.expected_version:
            raise HTTPException(409, "A demand is not approved or its version is stale")
        balance = demand.quantity - demand.allocated_quantity
        if balance <= 0:
            raise HTTPException(409, "A demand has no remaining quantity")
        remaining[demand.id] = balance

    site = db.get(Site, first.site_id)
    member = require_membership(
        db, user, organization_id, "procurement.create",
        buying_unit_id=site.buying_unit_id, site_id=site.id,
    )

    total = sum(remaining.values(), Decimal("0"))
    group = DemandConsolidation(
        organization_id=organization_id,
        site_id=first.site_id,
        item_id=first.item_id,
        spec_revision=first.spec_revision,
        unit_code=first.unit_code,
        need_by=first.need_by,
        total_quantity=total,
        created_by=user["user_id"],
    )
    db.add(group)
    db.flush()

    now = datetime.now(timezone.utc)
    for entry, demand in zip(payload.sources, ordered):
        result = db.execute(
            update(DemandLine)
            .where(
                DemandLine.id == demand.id,
                DemandLine.organization_id == organization_id,
                DemandLine.status == "Approved",
                DemandLine.version == entry.expected_version,
            )
            .values(
                status="Consolidated",
                version=DemandLine.version + 1,
                updated_at=now,
            )
        )
        if result.rowcount != 1:
            db.rollback()
            raise HTTPException(409, "A demand changed during consolidation; retry with current versions")

        db.add(DemandConsolidationMember(
            consolidation_id=group.id,
            source_demand_id=demand.id,
            included_quantity=remaining[demand.id],
        ))
        record_mutation(
            db,
            user_id=user["user_id"],
            actor_role=member.role,
            organization_id=organization_id,
            scope_type="site",
            scope_id=site.id,
            action="demand.consolidated",
            entity_type="DemandLine",
            entity_id=demand.id,
            entity_version=entry.expected_version + 1,
            reason="Demand included in consolidation",
            snapshot={
                "id": str(demand.id),
                "source_line_ref": demand.source_line_ref,
                "source_revision": demand.source_revision,
                "included_quantity": str(remaining[demand.id]),
                "status": "Consolidated",
                "version": entry.expected_version + 1,
                "consolidation_id": str(group.id),
            },
        )

    record_mutation(
        db,
        user_id=user["user_id"],
        actor_role=member.role,
        organization_id=organization_id,
        scope_type="site",
        scope_id=site.id,
        action="demand.consolidation.created",
        entity_type="DemandConsolidation",
        entity_id=group.id,
        entity_version=1,
        reason="Compatible approved demands consolidated",
        snapshot={
            "id": str(group.id),
            "source_demand_ids": [str(d.id) for d in ordered],
            "total_quantity": str(total),
            "unit": first.unit_code,
            "site_id": str(first.site_id),
            "need_by": first.need_by.isoformat(),
        },
    )
    db.commit()

    return {
        "id": str(group.id),
        "sourceDemandIds": [str(d.id) for d in ordered],
        "totalQuantity": str(total),
        "unit": first.unit_code,
        "status": "Consolidated",
    }


class DemandAmendmentRequest(BaseModel):
    model_config = ConfigDict(populate_by_name=True)
    source_revision: str = Field(alias="sourceRevision", min_length=1, max_length=80)
    expected_version: int = Field(alias="expectedVersion", ge=1)
    reason: str = Field(min_length=3, max_length=500)
    quantity: Decimal | None = Field(default=None, gt=0, max_digits=18, decimal_places=6)
    need_by: date | None = Field(default=None, alias="needBy")


@router.post("/{demand_id}/amendments", status_code=201)
def amend_demand(
    organization_id: UUID,
    demand_id: UUID,
    payload: DemandAmendmentRequest,
    user=Depends(get_current_user),
    db: Session = Depends(get_db),
):
    original = db.scalar(select(DemandLine).where(
        DemandLine.id == demand_id,
        DemandLine.organization_id == organization_id,
    ))
    if original is None:
        raise HTTPException(404, "Demand not found")

    site = db.get(Site, original.site_id)
    member = require_membership(
        db, user, organization_id, "procurement.create",
        buying_unit_id=site.buying_unit_id, site_id=site.id,
    )

    if original.version != payload.expected_version:
        raise HTTPException(409, "Demand version is stale")
    if original.status not in ("Draft", "Approved"):
        raise HTTPException(409, "Only Draft or Approved demands can be amended")
    if Decimal(original.allocated_quantity or 0) > 0:
        raise HTTPException(409, "Allocated demand cannot be amended")
    if payload.source_revision.strip() == original.source_revision:
        raise HTTPException(400, "Amendment must use a new source revision")

    amended = DemandLine(
        organization_id=original.organization_id,
        site_id=original.site_id,
        item_id=original.item_id,
        source_line_ref=original.source_line_ref,
        source_revision=payload.source_revision.strip(),
        spec_revision=original.spec_revision,
        quantity=payload.quantity if payload.quantity is not None else original.quantity,
        allocated_quantity=Decimal("0"),
        unit_code=original.unit_code,
        need_by=payload.need_by if payload.need_by is not None else original.need_by,
        requested_by=user["user_id"],
        status="Draft",
        previous_revision_id=original.id,
    )

    original.status = "Amended"
    original.version += 1
    db.add(amended)

    try:
        db.flush()
        record_mutation(
            db, user_id=user["user_id"], actor_role=member.role,
            organization_id=organization_id, scope_type="site",
            scope_id=site.id, action="demand.amended",
            entity_type="DemandLine", entity_id=original.id,
            entity_version=original.version, reason=payload.reason,
            snapshot={
                "id": str(original.id),
                "sourceLineRef": original.source_line_ref,
                "sourceRevision": original.source_revision,
                "status": original.status,
                "successorId": str(amended.id),
            },
        )
        record_mutation(
            db, user_id=user["user_id"], actor_role=member.role,
            organization_id=organization_id, scope_type="site",
            scope_id=site.id, action="demand.amendment_created",
            entity_type="DemandLine", entity_id=amended.id,
            entity_version=1, reason=payload.reason,
            snapshot={
                "id": str(amended.id),
                "sourceLineRef": amended.source_line_ref,
                "sourceRevision": amended.source_revision,
                "quantity": str(amended.quantity),
                "needBy": amended.need_by.isoformat(),
                "previousRevisionId": str(original.id),
                "status": amended.status,
            },
        )
        db.commit()
        db.refresh(amended)
    except IntegrityError:
        db.rollback()
        raise HTTPException(409, "This source revision already exists")

    return {
        "id": str(amended.id),
        "previousRevisionId": str(original.id),
        "sourceLineRef": amended.source_line_ref,
        "sourceRevision": amended.source_revision,
        "quantity": str(amended.quantity),
        "needBy": amended.need_by.isoformat(),
        "status": amended.status,
        "version": amended.version,
    }

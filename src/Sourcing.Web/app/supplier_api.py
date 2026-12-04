from datetime import datetime, timezone
from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel, Field
from sqlalchemy import select
from sqlalchemy.orm import Session

from .auth import get_current_user, require_membership
from .database import get_db
from .models import Supplier, SupplierScopeStatus, Category, Site
from .audit_helpers import record_mutation

# Supplier endpoints are grouped under the versioned API prefix.
router = APIRouter(prefix="/api/v1", tags=["Suppliers"])


# Validates the supplier details accepted during creation.
class SupplierCreate(BaseModel):
    supplier_code: str = Field(min_length=1, max_length=100)
    name: str = Field(min_length=1, max_length=250)


# Defines the category and site where a supplier is approved to operate.
class ScopeCreate(BaseModel):
    category_id: UUID
    site_id: UUID
    status: str = "pending"
    rule_version: str = "1.0"
    authorized_by: str = "demo"


# Creates a supplier within one organization; duplicate codes are rejected by the database constraint.
@router.post("/organizations/{organization_id}/suppliers")
def create_supplier(organization_id: UUID, payload: SupplierCreate,
                    user=Depends(get_current_user),
                    db: Session = Depends(get_db)):
    member = require_membership(db, user, organization_id, "procurement.create")
    item = Supplier(
        organization_id=organization_id,
        supplier_code=payload.supplier_code,
        name=payload.name,
    )
    db.add(item)
    db.flush()
    record_mutation(
        db, user_id=user["user_id"], actor_role=member.role,
        organization_id=organization_id, scope_type="organization",
        scope_id=organization_id, action="supplier.created",
        entity_type="Supplier", entity_id=item.id,
        entity_version=1, reason="Supplier created",
        snapshot={"supplier_code": item.supplier_code, "name": item.name,
                  "is_active": item.is_active},
    )
    try:
        db.commit()
    except Exception:
        db.rollback()
        raise HTTPException(409, "Supplier code already exists or organization is invalid")
    db.refresh(item)
    return {"id": str(item.id), "organization_id": str(item.organization_id),
            "supplier_code": item.supplier_code, "name": item.name}


# Returns only active suppliers belonging to the requested organization.
@router.get("/organizations/{organization_id}/suppliers")
def list_suppliers(organization_id: UUID, user=Depends(get_current_user),
                   db: Session = Depends(get_db)):
    require_membership(db, user, organization_id, "procurement.read")
    records = db.scalars(
        select(Supplier).where(
            Supplier.organization_id == organization_id,
            Supplier.is_active.is_(True)
        ).order_by(Supplier.supplier_code)
    ).all()
    return [{"id": str(x.id), "supplier_code": x.supplier_code,
             "name": x.name, "version": x.version} for x in records]


# Assigns a supplier to a category and site after checking organization ownership.
@router.post("/suppliers/{supplier_id}/scopes")
def assign_supplier_scope(supplier_id: UUID, payload: ScopeCreate,
                          user=Depends(get_current_user),
                          db: Session = Depends(get_db)):
    supplier = db.get(Supplier, supplier_id)
    category = db.get(Category, payload.category_id)
    site = db.get(Site, payload.site_id)

    if not supplier or not supplier.is_active:
        raise HTTPException(404, "Active supplier not found")
    if not category or not site:
        raise HTTPException(404, "Category or site not found")
    member = require_membership(
        db, user, supplier.organization_id,
        "procurement.update", site.buying_unit_id if site else None,
        payload.site_id
    )
# Prevents assigning a supplier to a category or site outside its organization.
    if category.organization_id != supplier.organization_id:
        raise HTTPException(403, "Category belongs to another organization")
    if site.organization_id != supplier.organization_id:
        raise HTTPException(403, "Site belongs to another organization")

    scope = SupplierScopeStatus(
        supplier_id=supplier.id,
        category_id=category.id,
        site_id=site.id,
        status=payload.status,
        effective_from=datetime.now(timezone.utc),
        rule_version=payload.rule_version,
        authorized_by=payload.authorized_by,
    )
    db.add(scope)
    db.flush()
    record_mutation(
        db, user_id=user["user_id"], actor_role=member.role,
        organization_id=supplier.organization_id, scope_type="site",
        scope_id=scope.site_id, action="supplier.scope_assigned",
        entity_type="SupplierScopeStatus", entity_id=scope.id,
        entity_version=1, reason="Supplier scope status assigned",
        snapshot={"supplier_id": str(scope.supplier_id),
                  "category_id": str(scope.category_id),
                  "site_id": str(scope.site_id), "status": scope.status,
                  "rule_version": scope.rule_version,
                  "authorized_by": scope.authorized_by},
    )
    db.commit()
    db.refresh(scope)
    return {"id": str(scope.id), "supplier_id": str(scope.supplier_id),
            "category_id": str(scope.category_id), "site_id": str(scope.site_id),
            "status": scope.status}

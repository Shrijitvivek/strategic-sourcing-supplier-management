# Category master data endpoints, scoped to the owning organization.
from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel, Field
from sqlalchemy import select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from .auth import get_current_user, require_membership
from .database import get_db
from .models import Category, Organization
from .audit_helpers import record_mutation

router = APIRouter(prefix="/api/v1/organizations/{organization_id}/categories",
                   tags=["Category Master Data"])


class CategoryCreate(BaseModel):
    # Require organization-specific category identifiers and names.
    code: str = Field(min_length=1, max_length=80)
    name: str = Field(min_length=1, max_length=200)


@router.post("")
def create_category(organization_id: UUID, payload: CategoryCreate,
                   user=Depends(get_current_user),
                   db: Session = Depends(get_db)):
    member = require_membership(db, user, organization_id, "master_data.create")
    # Prevent categories from being created for nonexistent organizations.
    if db.get(Organization, organization_id) is None:
        raise HTTPException(404, "Organization not found")

    category = Category(
        organization_id=organization_id,
        code=payload.code.strip(),
        name=payload.name.strip(),
    )
    db.add(category)
    db.flush()
    record_mutation(
        db, user_id=user["user_id"], actor_role=member.role,
        organization_id=organization_id, scope_type="organization",
        scope_id=organization_id, action="category.created",
        entity_type="Category", entity_id=category.id,
        entity_version=1, reason="Category created",
        snapshot={"code": category.code, "name": category.name,
                  "is_active": category.is_active},
    )

    try:
        db.commit()
        db.refresh(category)
    except IntegrityError:
        db.rollback()
        raise HTTPException(409, "Category code already exists in this organization")

    return {
        "id": str(category.id),
        "organization_id": str(category.organization_id),
        "code": category.code,
        "name": category.name,
    }


@router.get("")
def list_categories(organization_id: UUID, user=Depends(get_current_user),
                    db: Session = Depends(get_db)):
    require_membership(db, user, organization_id, "master_data.read")
    # Always filter by organization to prevent cross-organization data exposure.
    if db.get(Organization, organization_id) is None:
        raise HTTPException(404, "Organization not found")

    records = db.scalars(
        select(Category)
        .where(Category.organization_id == organization_id)
        .order_by(Category.code)
    ).all()

    return [
        {
            "id": str(item.id),
            "organization_id": str(item.organization_id),
            "code": item.code,
            "name": item.name,
        }
        for item in records
    ]


class CategoryUpdate(BaseModel):
    # Validate the replacement category name.
    name: str = Field(min_length=1, max_length=200)


@router.put("/{category_id}")
def update_category(
    organization_id: UUID,
    category_id: UUID,
    payload: CategoryUpdate,
    user=Depends(get_current_user),
    db: Session = Depends(get_db),
):
    member = require_membership(db, user, organization_id, "master_data.update")
    # Only update a category belonging to the requested organization.
    item = db.scalar(
        select(Category).where(
            Category.id == category_id,
            Category.organization_id == organization_id,
        )
    )
    if item is None:
        raise HTTPException(404, "Category not found")

    previous_version = item.version
    item.name = payload.name.strip()
    item.version = previous_version + 1
    record_mutation(
        db, user_id=user["user_id"], actor_role=member.role,
        organization_id=organization_id, scope_type="organization",
        scope_id=organization_id, action="category.updated",
        entity_type="Category", entity_id=item.id,
        entity_version=item.version, reason="Category name updated",
        snapshot={"code": item.code, "name": item.name,
                  "is_active": item.is_active},
        details={"previous_version": previous_version},
    )
    db.commit()
    db.refresh(item)

    return {
        "id": str(item.id),
        "organization_id": str(item.organization_id),
        "code": item.code,
        "name": item.name,
    }



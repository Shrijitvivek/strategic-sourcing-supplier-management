
import uuid
from datetime import date, datetime, timezone
from decimal import Decimal

from sqlalchemy import (
    Boolean,
    CheckConstraint,
    Date,
    DateTime,
    ForeignKey,
    Integer,
    JSON,
    Numeric,
    String,
    Text,
    UniqueConstraint,
)
from sqlalchemy.orm import Mapped, mapped_column

from .database import Base


# Generates a unique ID for each record
def new_id():
    return uuid.uuid4()


# Returns the current date and time in UTC
def utc_now():
    return datetime.now(timezone.utc)


# Adds common timestamp and status fields to models
class TimestampMixin:
    """Mixin class to add timestamp fields to models."""
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=utc_now, nullable=False
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=utc_now,
        onupdate=utc_now, nullable=False
    )
    version: Mapped[int] = mapped_column(Integer, default=1, nullable=False)
    is_active: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)


# Stores organization details
class Organization(TimestampMixin, Base):
    """Represents an organization in the system."""
    __tablename__ = "organizations"

    id: Mapped[uuid.UUID] = mapped_column(primary_key=True, default=new_id)
    code: Mapped[str] = mapped_column(String(80), unique=True, nullable=False)
    name: Mapped[str] = mapped_column(String(200), nullable=False)


# Stores buying units belonging to an organization
class BuyingUnit(TimestampMixin, Base):
    """Represents a buying unit in the system."""
    __tablename__ = "buying_units"
    __table_args__ = (
        UniqueConstraint("organization_id", "code", name="uq_buying_unit_org_code"),
    )

    id: Mapped[uuid.UUID] = mapped_column(primary_key=True, default=new_id)
    organization_id: Mapped[uuid.UUID] = mapped_column(
        ForeignKey("organizations.id"), nullable=False, index=True
    )
    code: Mapped[str] = mapped_column(String(80), nullable=False)
    name: Mapped[str] = mapped_column(String(200), nullable=False)


# Stores sites belonging to buying units
class Site(TimestampMixin, Base):
    """Represents a site in the system."""
    __tablename__ = "sites"
    __table_args__ = (
        UniqueConstraint("buying_unit_id", "code", name="uq_site_buying_unit_code"),
    )

    id: Mapped[uuid.UUID] = mapped_column(primary_key=True, default=new_id)
    organization_id: Mapped[uuid.UUID] = mapped_column(
        ForeignKey("organizations.id"), nullable=False, index=True
    )
    buying_unit_id: Mapped[uuid.UUID] = mapped_column(
        ForeignKey("buying_units.id"), nullable=False, index=True
    )
    code: Mapped[str] = mapped_column(String(80), nullable=False)
    name: Mapped[str] = mapped_column(String(200), nullable=False)
    address: Mapped[str | None] = mapped_column(Text)


# Stores procurement categories for each organization
class Category(TimestampMixin, Base):
    __tablename__ = "categories"
    __table_args__ = (
        UniqueConstraint("organization_id", "code", name="uq_category_org_code"),
    )

    id: Mapped[uuid.UUID] = mapped_column(primary_key=True, default=new_id)
    organization_id: Mapped[uuid.UUID] = mapped_column(
        ForeignKey("organizations.id"), nullable=False, index=True
    )
    code: Mapped[str] = mapped_column(String(80), nullable=False)
    name: Mapped[str] = mapped_column(String(200), nullable=False)


# Stores items and services offered or managed by an organization
class ItemOrService(TimestampMixin, Base):
    __tablename__ = "items_services"
    __table_args__ = (
        UniqueConstraint(
            "organization_id", "external_code",
            name="uq_item_org_external_code"
        ),
    )

    id: Mapped[uuid.UUID] = mapped_column(primary_key=True, default=new_id)
    organization_id: Mapped[uuid.UUID] = mapped_column(
        ForeignKey("organizations.id"), nullable=False, index=True
    )
    category_id: Mapped[uuid.UUID] = mapped_column(
        ForeignKey("categories.id"), nullable=False, index=True
    )
    external_code: Mapped[str] = mapped_column(String(100), nullable=False)
    name: Mapped[str] = mapped_column(String(250), nullable=False)
    description: Mapped[str | None] = mapped_column(Text)
    uom_code: Mapped[str] = mapped_column(
        ForeignKey("units_of_measure.code", name="fk_items_services_uom_code_units_of_measure"), nullable=False
    )
    currency_code: Mapped[str] = mapped_column(
        ForeignKey("currencies.code", name="fk_items_services_currency_code_currencies"), nullable=False
    )



# Preserves each original demand source line and revision.
class DemandLine(TimestampMixin, Base):
    __tablename__ = "demand_lines"
    __table_args__ = (
        UniqueConstraint(
            "organization_id", "source_line_ref", "source_revision",
            name="uq_demand_source_revision",
        ),
        CheckConstraint("quantity > 0", name="ck_demand_quantity_positive"),
    )

    id: Mapped[uuid.UUID] = mapped_column(primary_key=True, default=new_id)
    organization_id: Mapped[uuid.UUID] = mapped_column(
        ForeignKey("organizations.id"), nullable=False, index=True
    )
    site_id: Mapped[uuid.UUID] = mapped_column(
        ForeignKey("sites.id"), nullable=False, index=True
    )
    item_id: Mapped[uuid.UUID] = mapped_column(
        ForeignKey("items_services.id"), nullable=False, index=True
    )
    source_line_ref: Mapped[str] = mapped_column(String(160), nullable=False)
    source_revision: Mapped[str] = mapped_column(String(80), nullable=False)
    previous_revision_id: Mapped[uuid.UUID | None] = mapped_column(ForeignKey("demand_lines.id"), nullable=True, index=True)
    spec_revision: Mapped[str] = mapped_column(String(80), nullable=False)
    quantity: Mapped[Decimal] = mapped_column(Numeric(18, 6), nullable=False)
    allocated_quantity: Mapped[Decimal] = mapped_column(Numeric(18, 6), nullable=False, default=Decimal("0"), server_default="0")
    unit_code: Mapped[str] = mapped_column(
        ForeignKey("units_of_measure.code"), nullable=False
    )
    need_by: Mapped[date] = mapped_column(Date, nullable=False)
    requested_by: Mapped[str] = mapped_column(String(200), nullable=False)
    status: Mapped[str] = mapped_column(String(30), default="Draft", nullable=False)
    decision_by: Mapped[str | None] = mapped_column(String(200), nullable=True)
    decision_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    decision_reason: Mapped[str | None] = mapped_column(Text, nullable=True)


# Connects users to organizations and defines their roles and access scope
class Membership(TimestampMixin, Base):
    __tablename__ = "memberships"
    __table_args__ = (
        UniqueConstraint(
            "user_id", "organization_id", "buying_unit_id", "site_id",
            name="uq_membership_scope"
        ),
    )

    id: Mapped[uuid.UUID] = mapped_column(primary_key=True, default=new_id)
    user_id: Mapped[str] = mapped_column(String(200), nullable=False, index=True)
    organization_id: Mapped[uuid.UUID] = mapped_column(
        ForeignKey("organizations.id"), nullable=False, index=True
    )
    buying_unit_id: Mapped[uuid.UUID | None] = mapped_column(
        ForeignKey("buying_units.id"), index=True
    )
    site_id: Mapped[uuid.UUID | None] = mapped_column(
        ForeignKey("sites.id"), index=True
    )
    role: Mapped[str] = mapped_column(String(50), nullable=False)


# Stores supplier details separately for each organization
class Supplier(TimestampMixin, Base):
    __tablename__ = "suppliers"
    __table_args__ = (
        UniqueConstraint(
            "organization_id", "supplier_code",
            name="uq_supplier_org_code"
        ),
    )

    id: Mapped[uuid.UUID] = mapped_column(primary_key=True, default=new_id)
    organization_id: Mapped[uuid.UUID] = mapped_column(
        ForeignKey("organizations.id"), nullable=False, index=True
    )
    supplier_code: Mapped[str] = mapped_column(String(100), nullable=False)
    name: Mapped[str] = mapped_column(String(250), nullable=False)


# Tracks a supplier's approval status for a category and site
class SupplierScopeStatus(TimestampMixin, Base):
    __tablename__ = "supplier_scope_statuses"

    id: Mapped[uuid.UUID] = mapped_column(primary_key=True, default=new_id)
    supplier_id: Mapped[uuid.UUID] = mapped_column(
        ForeignKey("suppliers.id"), nullable=False, index=True
    )
    category_id: Mapped[uuid.UUID] = mapped_column(
        ForeignKey("categories.id"), nullable=False, index=True
    )
    site_id: Mapped[uuid.UUID] = mapped_column(
        ForeignKey("sites.id"), nullable=False, index=True
    )
    status: Mapped[str] = mapped_column(String(40), nullable=False)
    effective_from: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False
    )
    effective_to: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    rule_version: Mapped[str] = mapped_column(String(80), nullable=False)
    authorized_by: Mapped[str] = mapped_column(String(200), nullable=False)


# Stores references to supplier qualification documents
class QualificationEvidence(Base):
    __tablename__ = "qualification_evidence"

    id: Mapped[uuid.UUID] = mapped_column(primary_key=True, default=new_id)
    supplier_id: Mapped[uuid.UUID] = mapped_column(
        ForeignKey("suppliers.id"), nullable=False, index=True
    )
    supplier_scope_status_id: Mapped[uuid.UUID] = mapped_column(
        ForeignKey("supplier_scope_statuses.id"), nullable=False, index=True
    )
    file_reference: Mapped[str] = mapped_column(String(500), nullable=False)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=utc_now, nullable=False
    )


# Records user actions and changes for accountability
class AuditLog(Base):
    __tablename__ = "audit_logs"

    id: Mapped[uuid.UUID] = mapped_column(primary_key=True, default=new_id)
    actor_id: Mapped[str] = mapped_column(String(200), nullable=False, index=True)
    actor_role: Mapped[str] = mapped_column(String(50), nullable=False)
    organization_id: Mapped[uuid.UUID] = mapped_column(nullable=False, index=True)
    scope_type: Mapped[str] = mapped_column(String(50), nullable=False)
    scope_id: Mapped[uuid.UUID | None] = mapped_column(index=True)
    action: Mapped[str] = mapped_column(String(100), nullable=False)
    entity_type: Mapped[str] = mapped_column(String(100), nullable=False)
    entity_id: Mapped[uuid.UUID] = mapped_column(nullable=False, index=True)
    entity_version: Mapped[int] = mapped_column(Integer, nullable=False)
    reason: Mapped[str] = mapped_column(Text, nullable=False)
    details: Mapped[dict] = mapped_column(JSON, default=dict, nullable=False)
    occurred_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=utc_now, nullable=False, index=True
    )


# Stores previous versions of records to preserve their history
class RecordVersion(Base):
    __tablename__ = "record_versions"
    __table_args__ = (
        UniqueConstraint(
            "entity_type", "entity_id", "version",
            name="uq_record_entity_version"
        ),
    )

    id: Mapped[uuid.UUID] = mapped_column(primary_key=True, default=new_id)
    entity_type: Mapped[str] = mapped_column(String(100), nullable=False)
    entity_id: Mapped[uuid.UUID] = mapped_column(nullable=False, index=True)
    version: Mapped[int] = mapped_column(Integer, nullable=False)
    snapshot: Mapped[dict] = mapped_column(JSON, nullable=False)
    changed_by: Mapped[str] = mapped_column(String(200), nullable=False)
    reason: Mapped[str] = mapped_column(Text, nullable=False)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=utc_now, nullable=False
    )

    # Stores supported units of measure
class UnitOfMeasure(Base):
    __tablename__ = "units_of_measure"

    code: Mapped[str] = mapped_column(String(30), primary_key=True)
    name: Mapped[str] = mapped_column(String(100), nullable=False)
    version: Mapped[int] = mapped_column(Integer, default=1, nullable=False)
    is_active: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)


# Stores supported currencies
class Currency(Base):
    __tablename__ = "currencies"

    code: Mapped[str] = mapped_column(String(3), primary_key=True)
    name: Mapped[str] = mapped_column(String(100), nullable=False)
    version: Mapped[int] = mapped_column(Integer, default=1, nullable=False)
    is_active: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)


class DemandSplit(TimestampMixin, Base):
    __tablename__ = "demand_splits"
    __table_args__ = (
        CheckConstraint("quantity > 0", name="ck_demand_split_quantity_positive"),
    )

    id: Mapped[uuid.UUID] = mapped_column(primary_key=True, default=new_id)
    organization_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("organizations.id"), nullable=False, index=True)
    source_demand_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("demand_lines.id"), nullable=False, index=True)
    target_site_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("sites.id"), nullable=False, index=True)
    quantity: Mapped[Decimal] = mapped_column(Numeric(18, 6), nullable=False)
    created_by: Mapped[str] = mapped_column(String(200), nullable=False)


class DemandConsolidation(TimestampMixin, Base):
    __tablename__ = "demand_consolidations"

    id: Mapped[uuid.UUID] = mapped_column(primary_key=True, default=new_id)
    organization_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("organizations.id"), nullable=False, index=True)
    site_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("sites.id"), nullable=False)
    item_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("items_services.id"), nullable=False)
    spec_revision: Mapped[str] = mapped_column(String(80), nullable=False)
    unit_code: Mapped[str] = mapped_column(ForeignKey("units_of_measure.code"), nullable=False)
    need_by: Mapped[date] = mapped_column(Date, nullable=False)
    total_quantity: Mapped[Decimal] = mapped_column(Numeric(18, 6), nullable=False)
    created_by: Mapped[str] = mapped_column(String(200), nullable=False)


class DemandConsolidationMember(TimestampMixin, Base):
    __tablename__ = "demand_consolidation_members"
    __table_args__ = (
        UniqueConstraint("source_demand_id", name="uq_consolidation_source_demand"),
        CheckConstraint("included_quantity > 0", name="ck_consolidation_member_quantity_positive"),
    )

    id: Mapped[uuid.UUID] = mapped_column(primary_key=True, default=new_id)
    consolidation_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("demand_consolidations.id"), nullable=False, index=True)
    source_demand_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("demand_lines.id"), nullable=False, index=True)
    included_quantity: Mapped[Decimal] = mapped_column(Numeric(18, 6), nullable=False)

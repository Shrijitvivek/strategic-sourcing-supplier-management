from alembic import op
import sqlalchemy as sa

revision = "p02_demand_consolidation"
down_revision = "p02_demand_splits"
branch_labels = None
depends_on = None


def upgrade():
    op.create_table(
        "demand_consolidations",
        sa.Column("id", sa.Uuid(), primary_key=True),
        sa.Column("organization_id", sa.Uuid(), sa.ForeignKey("organizations.id"), nullable=False),
        sa.Column("site_id", sa.Uuid(), sa.ForeignKey("sites.id"), nullable=False),
        sa.Column("item_id", sa.Uuid(), sa.ForeignKey("items_services.id"), nullable=False),
        sa.Column("spec_revision", sa.String(80), nullable=False),
        sa.Column("unit_code", sa.String(80), sa.ForeignKey("units_of_measure.code"), nullable=False),
        sa.Column("need_by", sa.Date(), nullable=False),
        sa.Column("total_quantity", sa.Numeric(18, 6), nullable=False),
        sa.Column("created_by", sa.String(200), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.Column("version", sa.Integer(), server_default="1", nullable=False),
        sa.Column("is_active", sa.Boolean(), server_default=sa.true(), nullable=False),
        sa.CheckConstraint("total_quantity > 0", name="ck_demand_consolidation_total_positive"),
    )
    op.create_index("ix_demand_consolidations_organization_id", "demand_consolidations", ["organization_id"])

    op.create_table(
        "demand_consolidation_members",
        sa.Column("id", sa.Uuid(), primary_key=True),
        sa.Column("consolidation_id", sa.Uuid(), sa.ForeignKey("demand_consolidations.id"), nullable=False),
        sa.Column("source_demand_id", sa.Uuid(), sa.ForeignKey("demand_lines.id"), nullable=False),
        sa.Column("included_quantity", sa.Numeric(18, 6), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.Column("version", sa.Integer(), server_default="1", nullable=False),
        sa.Column("is_active", sa.Boolean(), server_default=sa.true(), nullable=False),
        sa.UniqueConstraint("source_demand_id", name="uq_consolidation_source_demand"),
        sa.CheckConstraint("included_quantity > 0", name="ck_consolidation_member_quantity_positive"),
    )
    op.create_index("ix_demand_consolidation_members_consolidation_id", "demand_consolidation_members", ["consolidation_id"])
    op.create_index("ix_demand_consolidation_members_source_demand_id", "demand_consolidation_members", ["source_demand_id"])


def downgrade():
    op.drop_index("ix_demand_consolidation_members_source_demand_id", table_name="demand_consolidation_members")
    op.drop_index("ix_demand_consolidation_members_consolidation_id", table_name="demand_consolidation_members")
    op.drop_table("demand_consolidation_members")
    op.drop_index("ix_demand_consolidations_organization_id", table_name="demand_consolidations")
    op.drop_table("demand_consolidations")

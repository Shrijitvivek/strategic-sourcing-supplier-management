from alembic import op
import sqlalchemy as sa

revision = "p02_demand_splits"
down_revision = "p02_demand_approval"
branch_labels = None
depends_on = None


def upgrade():
    op.add_column(
        "demand_lines",
        sa.Column("allocated_quantity", sa.Numeric(18, 6), nullable=False, server_default="0"),
    )
    op.create_table(
        "demand_splits",
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("organization_id", sa.Uuid(), nullable=False),
        sa.Column("source_demand_id", sa.Uuid(), nullable=False),
        sa.Column("target_site_id", sa.Uuid(), nullable=False),
        sa.Column("quantity", sa.Numeric(18, 6), nullable=False),
        sa.Column("created_by", sa.String(200), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.Column("version", sa.Integer(), server_default="1", nullable=False),
        sa.Column("is_active", sa.Boolean(), server_default=sa.true(), nullable=False),
        sa.CheckConstraint("quantity > 0", name="ck_demand_split_quantity_positive"),
        sa.ForeignKeyConstraint(["organization_id"], ["organizations.id"]),
        sa.ForeignKeyConstraint(["source_demand_id"], ["demand_lines.id"]),
        sa.ForeignKeyConstraint(["target_site_id"], ["sites.id"]),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index("ix_demand_splits_organization_id", "demand_splits", ["organization_id"])
    op.create_index("ix_demand_splits_source_demand_id", "demand_splits", ["source_demand_id"])
    op.create_index("ix_demand_splits_target_site_id", "demand_splits", ["target_site_id"])


def downgrade():
    op.drop_index("ix_demand_splits_target_site_id", table_name="demand_splits")
    op.drop_index("ix_demand_splits_source_demand_id", table_name="demand_splits")
    op.drop_index("ix_demand_splits_organization_id", table_name="demand_splits")
    op.drop_table("demand_splits")
    op.drop_column("demand_lines", "allocated_quantity")

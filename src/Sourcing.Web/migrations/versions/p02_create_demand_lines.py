"""P02 manual demand intake."""

from alembic import op
import sqlalchemy as sa

revision = "p02_demand_lines"
down_revision = "51f70b166a8d"
branch_labels = None
depends_on = None


def upgrade():
    op.create_table(
        "demand_lines",
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("organization_id", sa.Uuid(), nullable=False),
        sa.Column("site_id", sa.Uuid(), nullable=False),
        sa.Column("item_id", sa.Uuid(), nullable=False),
        sa.Column("source_line_ref", sa.String(160), nullable=False),
        sa.Column("source_revision", sa.String(80), nullable=False),
        sa.Column("spec_revision", sa.String(80), nullable=False),
        sa.Column("quantity", sa.Numeric(18, 6), nullable=False),
        sa.Column("unit_code", sa.String(30), nullable=False),
        sa.Column("need_by", sa.Date(), nullable=False),
        sa.Column("requested_by", sa.String(200), nullable=False),
        sa.Column("status", sa.String(30), server_default="Draft", nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("version", sa.Integer(), server_default="1", nullable=False),
        sa.Column("is_active", sa.Boolean(), server_default=sa.true(), nullable=False),
        sa.CheckConstraint("quantity > 0", name="ck_demand_quantity_positive"),
        sa.ForeignKeyConstraint(["organization_id"], ["organizations.id"]),
        sa.ForeignKeyConstraint(["site_id"], ["sites.id"]),
        sa.ForeignKeyConstraint(["item_id"], ["items_services.id"]),
        sa.ForeignKeyConstraint(["unit_code"], ["units_of_measure.code"]),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint(
            "organization_id", "source_line_ref", "source_revision",
            name="uq_demand_source_revision",
        ),
    )
    op.create_index("ix_demand_lines_organization_id", "demand_lines", ["organization_id"])
    op.create_index("ix_demand_lines_site_id", "demand_lines", ["site_id"])
    op.create_index("ix_demand_lines_item_id", "demand_lines", ["item_id"])


def downgrade():
    op.drop_index("ix_demand_lines_item_id", table_name="demand_lines")
    op.drop_index("ix_demand_lines_site_id", table_name="demand_lines")
    op.drop_index("ix_demand_lines_organization_id", table_name="demand_lines")
    op.drop_table("demand_lines")

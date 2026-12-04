from alembic import op
import sqlalchemy as sa

revision = "p02_demand_amendments"
down_revision = "p02_demand_consolidation"
branch_labels = None
depends_on = None

def upgrade():
    op.add_column("demand_lines", sa.Column("previous_revision_id", sa.Uuid(), sa.ForeignKey("demand_lines.id"), nullable=True))
    op.create_index("ix_demand_lines_previous_revision_id", "demand_lines", ["previous_revision_id"])

def downgrade():
    op.drop_index("ix_demand_lines_previous_revision_id", table_name="demand_lines")
    op.drop_column("demand_lines", "previous_revision_id")

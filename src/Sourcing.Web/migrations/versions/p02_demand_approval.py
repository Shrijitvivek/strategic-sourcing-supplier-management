"""P02 demand approval decisions."""

from alembic import op
import sqlalchemy as sa

revision = "p02_demand_approval"
down_revision = "p02_demand_lines"
branch_labels = None
depends_on = None


def upgrade():
    op.add_column("demand_lines", sa.Column("decision_by", sa.String(200), nullable=True))
    op.add_column("demand_lines", sa.Column("decision_at", sa.DateTime(timezone=True), nullable=True))
    op.add_column("demand_lines", sa.Column("decision_reason", sa.Text(), nullable=True))


def downgrade():
    op.drop_column("demand_lines", "decision_reason")
    op.drop_column("demand_lines", "decision_at")
    op.drop_column("demand_lines", "decision_by")

"""daily_counts: anonymous usage totals per day and event

Revision ID: 0003
Revises: 0002
"""
from alembic import op
import sqlalchemy as sa
revision = "0003"; down_revision = "0002"; branch_labels = None; depends_on = None

def upgrade():
    if "daily_counts" in sa.inspect(op.get_bind()).get_table_names(): return
    op.create_table("daily_counts", sa.Column("day", sa.String(10), primary_key=True), sa.Column("event", sa.String(32), primary_key=True),
        sa.Column("n", sa.Integer, nullable=False))

def downgrade():
    op.drop_table("daily_counts")

from alembic import op
import sqlalchemy as sa

revision = "0010_alert_subscriptions"
down_revision = "0009_model_registry"
branch_labels = None
depends_on = None

def upgrade():
    op.create_table(
        "alert_subscriptions",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("user_id", sa.Integer(), sa.ForeignKey("users.id", ondelete="CASCADE"), nullable=False),
        sa.Column("location_id", sa.Integer(), sa.ForeignKey("locations.id", ondelete="CASCADE"), nullable=False),
        sa.Column("threshold_aqi", sa.Float(), nullable=False, server_default="100"),
        sa.Column("enabled", sa.Boolean(), nullable=False, server_default=sa.true()),
        sa.Column("channel", sa.String(20), nullable=False, server_default="browser"),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now()),
        sa.UniqueConstraint("user_id", "location_id", name="uq_alert_user_location"),
    )
    op.create_index("ix_alert_subscriptions_user_id", "alert_subscriptions", ["user_id"])
    op.create_index("ix_alert_subscriptions_location_id", "alert_subscriptions", ["location_id"])

def downgrade():
    op.drop_table("alert_subscriptions")

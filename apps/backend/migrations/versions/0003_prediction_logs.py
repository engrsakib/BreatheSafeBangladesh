from alembic import op
import sqlalchemy as sa


revision = "0003_prediction_logs"
down_revision = "0002_guest_auth"
branch_labels = None
depends_on = None


def upgrade():
    op.create_table(
        "prediction_logs",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("prediction_type", sa.String(20), nullable=False),
        sa.Column("location_id", sa.Integer(), nullable=False),
        sa.Column("data_timestamp", sa.DateTime(timezone=True), nullable=False),
        sa.Column("generated_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("prediction", sa.Float(), nullable=False),
        sa.Column("horizon", sa.String(40), nullable=False),
        sa.Column("forecast_step", sa.Integer(), nullable=True),
        sa.Column("model", sa.String(80), nullable=False),
        sa.Column("model_version", sa.String(120), nullable=False),
        sa.Column("target", sa.String(120), nullable=False),
        sa.Column("input_features", sa.JSON(), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.CheckConstraint(
            "prediction_type IN ('hourly', 'forecast')",
            name="ck_prediction_logs_type",
        ),
    )
    op.create_index("ix_prediction_logs_prediction_type", "prediction_logs", ["prediction_type"])
    op.create_index("ix_prediction_logs_location_id", "prediction_logs", ["location_id"])
    op.create_index("ix_prediction_logs_data_timestamp", "prediction_logs", ["data_timestamp"])
    op.create_index("ix_prediction_logs_generated_at", "prediction_logs", ["generated_at"])


def downgrade():
    op.drop_index("ix_prediction_logs_generated_at", table_name="prediction_logs")
    op.drop_index("ix_prediction_logs_data_timestamp", table_name="prediction_logs")
    op.drop_index("ix_prediction_logs_location_id", table_name="prediction_logs")
    op.drop_index("ix_prediction_logs_prediction_type", table_name="prediction_logs")
    op.drop_table("prediction_logs")

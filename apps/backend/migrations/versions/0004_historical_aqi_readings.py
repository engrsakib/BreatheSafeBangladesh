from alembic import op
import sqlalchemy as sa


revision = "0004_historical_aqi_readings"
down_revision = "0003_prediction_logs"
branch_labels = None
depends_on = None


def upgrade():
    op.create_table(
        "historical_aqi_readings",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("location_id", sa.Integer(), sa.ForeignKey("locations.id", ondelete="CASCADE"), nullable=False),
        sa.Column("observed_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("aqi", sa.Float(), nullable=False),
        sa.Column("pm25", sa.Float(), nullable=True),
        sa.Column("pm10", sa.Float(), nullable=True),
        sa.Column("source", sa.String(80), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.UniqueConstraint("location_id", "observed_at", "source", name="uq_historical_aqi_location_time_source"),
    )
    op.create_index("ix_historical_aqi_location_observed_at", "historical_aqi_readings", ["location_id", "observed_at"])
    op.create_index("ix_historical_aqi_observed_at", "historical_aqi_readings", ["observed_at"])
    op.execute("""
        INSERT INTO historical_aqi_readings (location_id, observed_at, aqi, pm25, source)
        SELECT location_id, recorded_at AT TIME ZONE 'UTC', aqi, pm25, 'database reading'
        FROM air_quality_readings
        ON CONFLICT (location_id, observed_at, source) DO NOTHING
    """)


def downgrade():
    op.drop_index("ix_historical_aqi_observed_at", table_name="historical_aqi_readings")
    op.drop_index("ix_historical_aqi_location_observed_at", table_name="historical_aqi_readings")
    op.drop_table("historical_aqi_readings")

from alembic import op
import sqlalchemy as sa


revision = "0005_station_ingestion"
down_revision = "0004_historical_aqi_readings"
branch_labels = None
depends_on = None


def upgrade():
    op.add_column("air_quality_readings", sa.Column("source", sa.String(80), nullable=True))
    op.add_column("air_quality_readings", sa.Column("source_station_id", sa.String(120), nullable=True))
    op.add_column("air_quality_readings", sa.Column("ingested_at", sa.DateTime(timezone=True), nullable=True))
    op.create_index("ix_air_quality_readings_source_station_id", "air_quality_readings", ["source_station_id"])
    op.create_unique_constraint(
        "uq_air_quality_readings_location_station_time",
        "air_quality_readings",
        ["location_id", "source_station_id", "recorded_at"],
    )


def downgrade():
    op.drop_constraint("uq_air_quality_readings_location_station_time", "air_quality_readings", type_="unique")
    op.drop_index("ix_air_quality_readings_source_station_id", table_name="air_quality_readings")
    op.drop_column("air_quality_readings", "ingested_at")
    op.drop_column("air_quality_readings", "source_station_id")
    op.drop_column("air_quality_readings", "source")

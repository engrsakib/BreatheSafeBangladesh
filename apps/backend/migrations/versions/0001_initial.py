from alembic import op
import sqlalchemy as sa
revision = "0001_initial"; down_revision = None; branch_labels = None; depends_on = None
def upgrade():
    op.create_table("users", sa.Column("id", sa.Integer, primary_key=True), sa.Column("email", sa.String(255), unique=True), sa.Column("role", sa.String(30)))
    op.create_table("locations", sa.Column("id", sa.Integer, primary_key=True), sa.Column("name", sa.String(120), unique=True), sa.Column("city", sa.String(80)), sa.Column("latitude", sa.Float), sa.Column("longitude", sa.Float), sa.Column("created_at", sa.DateTime, server_default=sa.func.now()))
    op.create_table("air_quality_readings", sa.Column("id", sa.Integer, primary_key=True), sa.Column("location_id", sa.Integer), sa.Column("aqi", sa.Float), sa.Column("pm25", sa.Float), sa.Column("recorded_at", sa.DateTime))
def downgrade():
    op.drop_table("air_quality_readings"); op.drop_table("locations"); op.drop_table("users")

from alembic import op
import sqlalchemy as sa

revision = "0002_guest_auth"
down_revision = "0001_initial"
branch_labels = None
depends_on = None

def upgrade():
    op.alter_column("users", "email", existing_type=sa.String(255), nullable=True)
    op.add_column("users", sa.Column("auth_type", sa.String(30), nullable=False, server_default="guest"))
    op.add_column("users", sa.Column("status", sa.String(30), nullable=False, server_default="active"))
    op.add_column("users", sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False))
    op.add_column("users", sa.Column("last_seen_at", sa.DateTime(timezone=True), nullable=True))
    op.create_table("guest_credentials",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("user_id", sa.Integer(), sa.ForeignKey("users.id", ondelete="CASCADE"), nullable=False, unique=True),
        sa.Column("code_hash", sa.String(64), nullable=False, unique=True),
        sa.Column("code_last4", sa.String(4), nullable=False),
        sa.Column("expires_at", sa.DateTime(timezone=True)),
        sa.Column("revoked_at", sa.DateTime(timezone=True)),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.Column("last_used_at", sa.DateTime(timezone=True)),
    )
    op.create_index("ix_guest_credentials_user_id", "guest_credentials", ["user_id"])
    op.create_index("ix_guest_credentials_code_hash", "guest_credentials", ["code_hash"])
    op.create_table("sessions",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("user_id", sa.Integer(), sa.ForeignKey("users.id", ondelete="CASCADE"), nullable=False),
        sa.Column("token_hash", sa.String(64), nullable=False, unique=True),
        sa.Column("expires_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("revoked_at", sa.DateTime(timezone=True)),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.Column("last_seen_at", sa.DateTime(timezone=True)),
    )
    op.create_index("ix_sessions_user_id", "sessions", ["user_id"])
    op.create_index("ix_sessions_token_hash", "sessions", ["token_hash"])
    op.create_index("ix_sessions_expires_at", "sessions", ["expires_at"])
    op.create_table("saved_locations",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("user_id", sa.Integer(), sa.ForeignKey("users.id", ondelete="CASCADE"), nullable=False),
        sa.Column("location_id", sa.Integer(), sa.ForeignKey("locations.id", ondelete="CASCADE"), nullable=False),
        sa.Column("is_default", sa.Boolean(), nullable=False, server_default=sa.false()),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.UniqueConstraint("user_id", "location_id", name="uq_saved_location_user_location"),
    )
    op.create_index("ix_saved_locations_user_id", "saved_locations", ["user_id"])
    op.create_index("ix_saved_locations_location_id", "saved_locations", ["location_id"])

def downgrade():
    op.drop_table("saved_locations")
    op.drop_table("sessions")
    op.drop_table("guest_credentials")
    op.drop_column("users", "last_seen_at")
    op.drop_column("users", "created_at")
    op.drop_column("users", "status")
    op.drop_column("users", "auth_type")
    op.alter_column("users", "email", existing_type=sa.String(255), nullable=False)

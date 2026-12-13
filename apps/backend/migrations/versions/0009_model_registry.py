from alembic import op
import sqlalchemy as sa

revision = "0009_model_registry"
down_revision = "0008_rag_documents"
branch_labels = None
depends_on = None


def upgrade():
    op.create_table(
        "model_registry",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("model_key", sa.String(80), nullable=False),
        sa.Column("display_name", sa.String(120), nullable=False),
        sa.Column("family", sa.String(40), nullable=False),
        sa.Column("artifact_path", sa.String(500), nullable=False),
        sa.Column("target", sa.String(120), nullable=False),
        sa.Column("lifecycle_status", sa.String(20), nullable=False, server_default="candidate"),
        sa.Column("validation_status", sa.String(20), nullable=False, server_default="pending"),
        sa.Column("validation_error", sa.Text(), nullable=True),
        sa.Column("metadata_json", sa.JSON(), nullable=True),
        sa.Column("comparison_metrics", sa.JSON(), nullable=True),
        sa.Column("is_active", sa.Boolean(), nullable=False, server_default=sa.false()),
        sa.Column("validated_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("activated_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.UniqueConstraint("model_key", name="uq_model_registry_model_key"),
    )
    op.create_index("ix_model_registry_lifecycle_status", "model_registry", ["lifecycle_status"])
    op.create_index("ix_model_registry_is_active", "model_registry", ["is_active"])
    op.create_index(
        "uq_model_registry_one_active",
        "model_registry",
        ["is_active"],
        unique=True,
        postgresql_where=sa.text("is_active = true"),
    )


def downgrade():
    op.drop_index("uq_model_registry_one_active", table_name="model_registry")
    op.drop_index("ix_model_registry_is_active", table_name="model_registry")
    op.drop_index("ix_model_registry_lifecycle_status", table_name="model_registry")
    op.drop_table("model_registry")

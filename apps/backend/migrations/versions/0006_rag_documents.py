from alembic import op
import sqlalchemy as sa
from pgvector.sqlalchemy import Vector

revision = "0008_rag_documents"
down_revision = "0007_audit_events"
branch_labels = None
depends_on = None


def upgrade():
    op.execute("CREATE EXTENSION IF NOT EXISTS vector")
    op.create_table(
        "rag_documents",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("title", sa.String(255), nullable=False),
        sa.Column("source", sa.String(500), nullable=False, unique=True),
        sa.Column("content_hash", sa.String(64), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
    )
    op.create_table(
        "rag_document_chunks",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("document_id", sa.Integer(), sa.ForeignKey("rag_documents.id", ondelete="CASCADE"), nullable=False),
        sa.Column("chunk_index", sa.Integer(), nullable=False),
        sa.Column("content", sa.Text(), nullable=False),
        sa.Column("embedding", Vector(768), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.UniqueConstraint("document_id", "chunk_index", name="uq_rag_chunk_document_index"),
    )
    op.create_index("ix_rag_document_chunks_document_id", "rag_document_chunks", ["document_id"])
    op.execute("CREATE INDEX ix_rag_document_chunks_embedding ON rag_document_chunks USING hnsw (embedding vector_cosine_ops)")


def downgrade():
    op.drop_index("ix_rag_document_chunks_embedding", table_name="rag_document_chunks")
    op.drop_index("ix_rag_document_chunks_document_id", table_name="rag_document_chunks")
    op.drop_table("rag_document_chunks")
    op.drop_table("rag_documents")

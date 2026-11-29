"""Schema inicial e índice vetorial de referências YAMNet."""
import sqlalchemy as sa
from alembic import op
from pgvector.sqlalchemy import Vector

revision = "0001"
down_revision = None
branch_labels = None
depends_on = None


def upgrade():
    postgres = op.get_bind().dialect.name == "postgresql"
    if postgres:
        op.execute("CREATE EXTENSION IF NOT EXISTS vector")
    op.create_table("sessions", sa.Column("id", sa.String(36), primary_key=True),
        sa.Column("token_hash", sa.String(64), nullable=False, unique=True),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False))
    op.create_table("species", sa.Column("id", sa.String(100), primary_key=True),
        sa.Column("scientific_name", sa.String(200), nullable=False), sa.Column("common_name", sa.String(200)),
        sa.Column("group", sa.String(100), nullable=False), sa.Column("region", sa.String(200)),
        sa.Column("taxonomy_url", sa.String(500), nullable=False), sa.Column("habitat", sa.Text()),
        sa.Column("validated", sa.Boolean(), nullable=False))
    op.create_index("ix_species_scientific_name", "species", ["scientific_name"])
    op.create_table("recordings", sa.Column("id", sa.String(36), primary_key=True),
        sa.Column("session_id", sa.String(36), sa.ForeignKey("sessions.id"), nullable=False),
        sa.Column("filename", sa.String(200), nullable=False), sa.Column("object_key", sa.String(200), nullable=False),
        sa.Column("sha256", sa.String(64), nullable=False), sa.Column("duration", sa.Float(), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False))
    op.create_index("ix_recordings_session_id", "recordings", ["session_id"])
    op.create_table("identifications", sa.Column("id", sa.String(36), primary_key=True),
        sa.Column("recording_id", sa.String(36), sa.ForeignKey("recordings.id"), nullable=False, unique=True),
        sa.Column("session_id", sa.String(36), sa.ForeignKey("sessions.id"), nullable=False),
        sa.Column("state", sa.String(20), nullable=False), sa.Column("stage", sa.String(50), nullable=False),
        sa.Column("result", sa.JSON()), sa.Column("error", sa.Text()),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False))
    op.create_index("ix_identifications_session_id", "identifications", ["session_id"])
    op.create_table("references", sa.Column("id", sa.String(36), primary_key=True),
        sa.Column("species_id", sa.String(100), sa.ForeignKey("species.id"), nullable=False),
        sa.Column("source", sa.String(60), nullable=False), sa.Column("source_id", sa.String(200), nullable=False),
        sa.Column("original_url", sa.String(1000), nullable=False), sa.Column("audio_url", sa.String(1000), nullable=False),
        sa.Column("author", sa.Text(), nullable=False), sa.Column("license", sa.String(100), nullable=False),
        sa.Column("license_url", sa.String(500), nullable=False), sa.Column("sha256", sa.String(64), unique=True),
        sa.Column("object_key", sa.String(200)), sa.Column("duration", sa.Float()), sa.Column("format", sa.String(30)),
        sa.Column("quality", sa.String(100)), sa.Column("recorded_at", sa.String(100)),
        sa.Column("validation_state", sa.String(40), nullable=False), sa.Column("processing_version", sa.String(50)),
        sa.Column("embedding", Vector(1024) if postgres else sa.JSON()),
        sa.Column("provenance", sa.JSON(), nullable=False), sa.UniqueConstraint("source", "source_id"))
    op.create_index("ix_references_species_id", "references", ["species_id"])
    if postgres:
        op.execute('CREATE INDEX ix_references_embedding ON "references" USING hnsw (embedding vector_cosine_ops)')


def downgrade():
    for table in ["references", "identifications", "recordings", "species", "sessions"]:
        op.drop_table(table)

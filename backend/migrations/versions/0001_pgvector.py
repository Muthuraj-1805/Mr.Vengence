"""Enable pgvector for the ALTER database."""

from alembic import op

revision = "0001_pgvector"
down_revision = None
branch_labels = None
depends_on = None


def upgrade():
    op.execute("CREATE EXTENSION IF NOT EXISTS vector")


def downgrade():
    # Keep a potentially shared extension and its data in place.
    pass


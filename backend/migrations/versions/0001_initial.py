"""Initial application tables."""
from alembic import op
from app import Base

revision = '0001'
down_revision = None
branch_labels = None
depends_on = None

def upgrade():
    Base.metadata.create_all(bind=op.get_bind(), tables=[Base.metadata.tables[name] for name in ('profiles', 'contacts', 'import_batches', 'drafts', 'events')])

def downgrade():
    Base.metadata.drop_all(bind=op.get_bind(), tables=[Base.metadata.tables[name] for name in ('events', 'drafts', 'import_batches', 'contacts', 'profiles')])

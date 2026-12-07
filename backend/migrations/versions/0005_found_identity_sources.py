"""Give found and verified identity sources equal scoring weight."""
from decimal import Decimal
from alembic import op
import sqlalchemy as sa

revision = '0005'
down_revision = '0004'
branch_labels = None
depends_on = None

def recalculate(counted_statuses):
    connection = op.get_bind()
    metadata = sa.MetaData()
    emails = sa.Table('founder_emails', metadata, autoload_with=connection)
    evidence = sa.Table('identity_evidence', metadata, autoload_with=connection)
    sources = ('company_website', 'linkedin', 'public_interview_or_article')
    for email_id in connection.execute(sa.select(emails.c.id)).scalars():
        rows = connection.execute(sa.select(evidence.c.source_type, evidence.c.status).where(evidence.c.email_id == email_id)).mappings().all()
        count = sum(any(row['source_type'] == source and (row['status'] or '').strip().lower().replace(' ', '').replace('_', '') in counted_statuses for row in rows) for source in sources)
        score = Decimal(str(round(count * 100 / len(sources), 2)))
        connection.execute(emails.update().where(emails.c.id == email_id).values(identity_accuracy_score=score))

def upgrade():
    recalculate({'found', 'verified'})

def downgrade():
    recalculate({'verified'})

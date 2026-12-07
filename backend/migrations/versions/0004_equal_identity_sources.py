"""Recalculate identity scores using equal weights for the three sources."""
from decimal import Decimal
from alembic import op
import sqlalchemy as sa
from verification import calculate_scores

revision = '0004'
down_revision = '0003'
branch_labels = None
depends_on = None

def upgrade():
    connection = op.get_bind()
    metadata = sa.MetaData()
    emails = sa.Table('founder_emails', metadata, autoload_with=connection)
    evidence = sa.Table('identity_evidence', metadata, autoload_with=connection)
    for email_id in connection.execute(sa.select(emails.c.id)).scalars():
        rows = connection.execute(sa.select(evidence.c.source_type, evidence.c.status).where(evidence.c.email_id == email_id)).mappings().all()
        _, identity = calculate_scores({'identity_accuracy': {'evidence': [dict(row) for row in rows]}})
        connection.execute(emails.update().where(emails.c.id == email_id).values(identity_accuracy_score=Decimal(str(identity))))

def downgrade():
    connection = op.get_bind()
    metadata = sa.MetaData()
    emails = sa.Table('founder_emails', metadata, autoload_with=connection)
    evidence = sa.Table('identity_evidence', metadata, autoload_with=connection)
    old_criteria = (('company_website', 'founder_name', 20), ('company_website', 'company_domain', 20), ('linkedin', 'founder_company', 30), ('public_interview_or_article', 'email_address', 30))
    for email_id in connection.execute(sa.select(emails.c.id)).scalars():
        rows = connection.execute(sa.select(evidence.c.source_type, evidence.c.status, evidence.c.supports).where(evidence.c.email_id == email_id)).mappings().all()
        score = sum(points for source, fact, points in old_criteria if any(row['source_type'] == source and (row['status'] or '').strip().lower() == 'verified' and fact in (row['supports'] or []) for row in rows))
        connection.execute(emails.update().where(emails.c.id == email_id).values(identity_accuracy_score=score))

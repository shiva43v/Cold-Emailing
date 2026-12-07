"""Persist verification scores and backfill existing evidence."""
from decimal import Decimal
from alembic import op
import sqlalchemy as sa
from verification import calculate_scores

revision = '0003'
down_revision = '0002'
branch_labels = None
depends_on = None

def upgrade():
    op.add_column('founder_emails', sa.Column('deliverability_score', sa.Numeric(5, 2), server_default='0', nullable=False))
    op.add_column('founder_emails', sa.Column('identity_accuracy_score', sa.Numeric(5, 2), server_default='0', nullable=False))
    connection = op.get_bind()
    metadata = sa.MetaData()
    emails = sa.Table('founder_emails', metadata, autoload_with=connection)
    checks = sa.Table('deliverability_checks', metadata, autoload_with=connection)
    evidence = sa.Table('identity_evidence', metadata, autoload_with=connection)
    for email_id in connection.execute(sa.select(emails.c.id)).scalars():
        check_rows = connection.execute(sa.select(checks.c.provider, checks.c.status).where(checks.c.email_id == email_id)).mappings().all()
        evidence_rows = connection.execute(sa.select(evidence.c.source_type, evidence.c.status, evidence.c.supports).where(evidence.c.email_id == email_id)).mappings().all()
        delivery, identity = calculate_scores({'deliverability': {'checks': [dict(row) for row in check_rows]}, 'identity_accuracy': {'evidence': [dict(row) for row in evidence_rows]}})
        connection.execute(emails.update().where(emails.c.id == email_id).values(deliverability_score=Decimal(str(delivery)), identity_accuracy_score=Decimal(str(identity))))

def downgrade():
    op.drop_column('founder_emails', 'identity_accuracy_score')
    op.drop_column('founder_emails', 'deliverability_score')

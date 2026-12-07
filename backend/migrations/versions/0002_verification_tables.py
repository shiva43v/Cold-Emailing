"""Store companies, founders and their verification evidence."""
from alembic import op
import sqlalchemy as sa

revision = '0002'
down_revision = '0001'
branch_labels = None
depends_on = None

def upgrade():
    op.create_table('companies', sa.Column('id', sa.Integer(), primary_key=True), sa.Column('name', sa.String(200), nullable=False), sa.Column('name_key', sa.String(200), nullable=False, unique=True), sa.Column('website', sa.Text(), nullable=False))
    op.create_table('founders', sa.Column('id', sa.Integer(), primary_key=True), sa.Column('company_id', sa.Integer(), sa.ForeignKey('companies.id'), nullable=False), sa.Column('name', sa.String(200), nullable=False), sa.Column('name_key', sa.String(200), nullable=False), sa.UniqueConstraint('company_id', 'name_key', name='uq_founder_company_name'))
    op.create_table('founder_emails', sa.Column('id', sa.Integer(), primary_key=True), sa.Column('founder_id', sa.Integer(), sa.ForeignKey('founders.id'), nullable=False), sa.Column('address', sa.String(320), nullable=False), sa.Column('source', sa.Text(), nullable=False), sa.Column('deliverability_status', sa.String(100), nullable=False), sa.Column('identity_status', sa.String(100), nullable=False), sa.Column('active', sa.Boolean(), nullable=False), sa.UniqueConstraint('founder_id', 'address', name='uq_founder_email_address'))
    op.create_table('deliverability_checks', sa.Column('id', sa.Integer(), primary_key=True), sa.Column('email_id', sa.Integer(), sa.ForeignKey('founder_emails.id'), nullable=False), sa.Column('provider', sa.String(100), nullable=False), sa.Column('status', sa.String(100), nullable=False), sa.Column('checked_at', sa.String(100), nullable=False), sa.Column('notes', sa.Text(), nullable=False))
    op.create_table('identity_evidence', sa.Column('id', sa.Integer(), primary_key=True), sa.Column('email_id', sa.Integer(), sa.ForeignKey('founder_emails.id'), nullable=False), sa.Column('source_type', sa.String(100), nullable=False), sa.Column('status', sa.String(100), nullable=False), sa.Column('supports', sa.JSON(), nullable=False), sa.Column('url', sa.Text(), nullable=False), sa.Column('checked_at', sa.String(100), nullable=False), sa.Column('notes', sa.Text(), nullable=False))

def downgrade():
    for table in ('identity_evidence', 'deliverability_checks', 'founder_emails', 'founders', 'companies'):
        op.drop_table(table)

from datetime import datetime, timezone

from decimal import Decimal
from sqlalchemy import Boolean, DateTime, ForeignKey, Integer, JSON, Numeric, String, Text, UniqueConstraint
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column
from sqlalchemy.ext.mutable import MutableList


class Base(DeclarativeBase): pass

class Profile(Base):
    __tablename__ = 'profiles'
    id: Mapped[int] = mapped_column(primary_key=True, default=1)
    name: Mapped[str] = mapped_column(String(200), default='')
    desired_role: Mapped[str] = mapped_column(Text, default='')
    skills: Mapped[str] = mapped_column(Text, default='')
    interests: Mapped[str] = mapped_column(Text, default='')
    education: Mapped[str] = mapped_column(Text, default='')
    experience: Mapped[str] = mapped_column(Text, default='')
    resume_facts: Mapped[str] = mapped_column(Text, default='')

class Contact(Base):
    __tablename__ = 'contacts'
    id: Mapped[int] = mapped_column(primary_key=True)
    name: Mapped[str] = mapped_column(String(200))
    company: Mapped[str] = mapped_column(String(200))
    email: Mapped[str] = mapped_column(String(320), unique=True, index=True)
    role: Mapped[str] = mapped_column(String(200), default='')
    background: Mapped[str] = mapped_column(Text, default='')
    company_description: Mapped[str] = mapped_column(Text, default='')
    source: Mapped[str] = mapped_column(Text, default='')
    status: Mapped[str] = mapped_column(String(30), default='new')

class ImportBatch(Base):
    __tablename__ = 'import_batches'
    id: Mapped[int] = mapped_column(primary_key=True)
    filename: Mapped[str] = mapped_column(String(255))
    mapping: Mapped[str] = mapped_column(Text)
    imported: Mapped[int] = mapped_column(Integer)
    skipped: Mapped[int] = mapped_column(Integer)
    invalid: Mapped[int] = mapped_column(Integer)
    errors: Mapped[str] = mapped_column(Text)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=lambda: datetime.now(timezone.utc))

class Draft(Base):
    __tablename__ = 'drafts'
    id: Mapped[int] = mapped_column(primary_key=True)
    contact_id: Mapped[int] = mapped_column(ForeignKey('contacts.id'))
    subject: Mapped[str] = mapped_column(Text)
    body: Mapped[str] = mapped_column(Text)
    method: Mapped[str] = mapped_column(String(40))
    facts: Mapped[str] = mapped_column(Text)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=lambda: datetime.now(timezone.utc))

class Event(Base):
    __tablename__ = 'events'
    id: Mapped[int] = mapped_column(primary_key=True)
    contact_id: Mapped[int] = mapped_column(ForeignKey('contacts.id'))
    status: Mapped[str] = mapped_column(String(30))
    note: Mapped[str] = mapped_column(Text, default='')
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=lambda: datetime.now(timezone.utc))

class Company(Base):
    __tablename__ = 'companies'
    id: Mapped[int] = mapped_column(primary_key=True)
    name: Mapped[str] = mapped_column(String(200))
    name_key: Mapped[str] = mapped_column(String(200), unique=True)
    website: Mapped[str] = mapped_column(Text, default='')

class Founder(Base):
    __tablename__ = 'founders'
    __table_args__ = (UniqueConstraint('company_id', 'name_key', name='uq_founder_company_name'),)
    id: Mapped[int] = mapped_column(primary_key=True)
    company_id: Mapped[int] = mapped_column(ForeignKey('companies.id'))
    name: Mapped[str] = mapped_column(String(200))
    name_key: Mapped[str] = mapped_column(String(200))

class FounderEmail(Base):
    __tablename__ = 'founder_emails'
    __table_args__ = (UniqueConstraint('founder_id', 'address', name='uq_founder_email_address'),)
    id: Mapped[int] = mapped_column(primary_key=True)
    founder_id: Mapped[int] = mapped_column(ForeignKey('founders.id'))
    address: Mapped[str] = mapped_column(String(320), default='')
    source: Mapped[str] = mapped_column(Text, default='')
    deliverability_status: Mapped[str] = mapped_column(String(100), default='')
    identity_status: Mapped[str] = mapped_column(String(100), default='')
    active: Mapped[bool] = mapped_column(Boolean, default=True)
    deliverability_score: Mapped[Decimal] = mapped_column(Numeric(5, 2), default=0, nullable=False)
    identity_accuracy_score: Mapped[Decimal] = mapped_column(Numeric(5, 2), default=0, nullable=False)

class DeliverabilityCheck(Base):
    __tablename__ = 'deliverability_checks'
    id: Mapped[int] = mapped_column(primary_key=True)
    email_id: Mapped[int] = mapped_column(ForeignKey('founder_emails.id'))
    provider: Mapped[str] = mapped_column(String(100), default='')
    status: Mapped[str] = mapped_column(String(100), default='')
    checked_at: Mapped[str] = mapped_column(String(100), default='')
    notes: Mapped[str] = mapped_column(Text, default='')

class IdentityEvidence(Base):
    __tablename__ = 'identity_evidence'
    id: Mapped[int] = mapped_column(primary_key=True)
    email_id: Mapped[int] = mapped_column(ForeignKey('founder_emails.id'))
    source_type: Mapped[str] = mapped_column(String(100), default='')
    status: Mapped[str] = mapped_column(String(100), default='')
    supports: Mapped[list] = mapped_column(MutableList.as_mutable(JSON), default=list)
    url: Mapped[str] = mapped_column(Text, default='')
    checked_at: Mapped[str] = mapped_column(String(100), default='')
    notes: Mapped[str] = mapped_column(Text, default='')


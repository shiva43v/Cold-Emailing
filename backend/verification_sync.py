"""Synchronize the JSON source into normalized verification tables."""
import json
import os
from pathlib import Path
from threading import Lock

from email_validator import EmailNotValidError, validate_email
from sqlalchemy import delete, select, update
from models import Company, Founder, FounderEmail, DeliverabilityCheck, IdentityEvidence, Contact, Draft
from score_service import recalculate_scores

_lock = Lock()

def text(value, limit=None):
    if value is None:
        return ''
    if not isinstance(value, str):
        raise ValueError('Expected a string')
    value = value.strip()
    if limit and len(value) > limit:
        raise ValueError('Field too long')
    return value

def parse_source(path=None):
    path = Path(path or os.getenv('COMPANY_DATA_PATH', Path(__file__).resolve().parent.parent / 'sample_companies.json'))
    with path.open(encoding='utf-8') as f:
        data = json.load(f)
    if not isinstance(data, dict) or not isinstance(data.get('companies'), list):
        raise ValueError('companies must be an array')
    if data.get('schema_version', '1.0') != '1.0':
        raise ValueError('Unsupported schema version')
    records = []
    seen = set()
    for company in data['companies']:
        if not isinstance(company, dict) or not isinstance(company.get('founders', []), list):
            raise ValueError('Invalid company')
        company_name = text(company.get('name'), 200)
        if not company_name: raise ValueError('Company name is required')
        website = text(company.get('website'))
        if not company.get('founders'):
            records.append({'company': company_name, 'website': website, 'founder': None})
        for founder in company.get('founders', []):
            if not isinstance(founder, dict): raise ValueError('Invalid founder')
            founder_name = text(founder.get('name'), 200)
            if not founder_name: raise ValueError('Founder name is required')
            email = founder.get('email') or {}
            if not isinstance(email, dict): raise ValueError('Invalid email')
            address = text(email.get('address'), 320).lower()
            if address:
                try:
                    address = validate_email(address, check_deliverability=False).normalized.lower()
                except EmailNotValidError as exc:
                    raise ValueError('Invalid founder email address') from exc
            identity = email.get('identity_accuracy') or {}
            delivery = email.get('deliverability') or {}
            if not isinstance(identity, dict) or not isinstance(delivery, dict): raise ValueError('Invalid verification data')
            checks = delivery.get('checks') or []
            evidence = identity.get('evidence') or []
            if not isinstance(checks, list) or not isinstance(evidence, list): raise ValueError('Invalid verification evidence')
            clean_checks = []
            for check in checks:
                if not isinstance(check, dict): raise ValueError('Invalid check')
                clean_checks.append({k: text(check.get(k), 100 if k in ('provider', 'status', 'checked_at') else None) for k in ('provider', 'status', 'checked_at', 'notes')})
            clean_evidence = []
            for item in evidence:
                if not isinstance(item, dict): raise ValueError('Invalid evidence')
                supports = item.get('supports') or []
                if not isinstance(supports, list) or not all(isinstance(s, str) for s in supports): raise ValueError('Invalid evidence supports')
                clean_evidence.append({**{k: text(item.get(k), 100 if k in ('source_type', 'status', 'checked_at') else None) for k in ('source_type', 'status', 'url', 'checked_at', 'notes')}, 'supports': supports})
            key = (company_name.casefold(), founder_name.casefold(), address)
            if key in seen: raise ValueError('Duplicate founder email')
            seen.add(key)
            records.append({'company': company_name, 'website': website, 'founder': founder_name, 'address': address, 'source': text(email.get('source')), 'deliverability_status': text(delivery.get('overall_status'), 100), 'identity_status': text(identity.get('overall_status'), 100), 'checks': clean_checks, 'evidence': clean_evidence})
    return records

def sync_source(db, path=None, *, replace=False):
    with _lock:
        records = parse_source(path)
        try:
            if replace:
                db.execute(update(FounderEmail).values(active=False))
            email_ids = []
            for row in records:
                company_key = row['company'].casefold()
                company = db.scalar(select(Company).where(Company.name_key == company_key))
                if not company:
                    company = Company(name=row['company'], name_key=company_key, website=row['website']); db.add(company); db.flush()
                company.name = row['company']; company.website = row['website']
                if row['founder'] is None:
                    continue
                founder_key = row['founder'].casefold()
                founder = db.scalar(select(Founder).where(Founder.company_id == company.id, Founder.name_key == founder_key))
                if not founder:
                    founder = Founder(company_id=company.id, name=row['founder'], name_key=founder_key); db.add(founder); db.flush()
                founder.name = row['founder']
                email = db.scalar(select(FounderEmail).where(FounderEmail.founder_id == founder.id, FounderEmail.address == row['address']))
                if not email:
                    email = FounderEmail(founder_id=founder.id, address=row['address']); db.add(email); db.flush()
                email.source = row['source']; email.deliverability_status = row['deliverability_status']; email.identity_status = row['identity_status']; email.active = True
                email_ids.append(email.id)
                existing_checks = db.scalars(select(DeliverabilityCheck).where(DeliverabilityCheck.email_id == email.id).order_by(DeliverabilityCheck.id)).all()
                old_checks = [{key: getattr(item, key) for key in ('provider', 'status', 'checked_at', 'notes')} for item in existing_checks]
                if old_checks != row['checks']:
                    db.execute(delete(DeliverabilityCheck).where(DeliverabilityCheck.email_id == email.id))
                    db.add_all([DeliverabilityCheck(email_id=email.id, **check) for check in row['checks']])
                existing_evidence = db.scalars(select(IdentityEvidence).where(IdentityEvidence.email_id == email.id).order_by(IdentityEvidence.id)).all()
                old_evidence = [{key: getattr(item, key) for key in ('source_type', 'status', 'url', 'checked_at', 'notes', 'supports')} for item in existing_evidence]
                if old_evidence != row['evidence']:
                    db.execute(delete(IdentityEvidence).where(IdentityEvidence.email_id == email.id))
                    db.add_all([IdentityEvidence(email_id=email.id, **item) for item in row['evidence']])
                # Existing contacts and their outreach history are never overwritten.
                if row['address'] and not db.scalar(select(Contact).where(Contact.email == row['address'])):
                    db.add(Contact(name=row['founder'], company=row['company'], email=row['address'], source='Imported file: sample_companies.json'))
            db.flush()
            recalculate_scores(db, email_ids)
            db.commit()
        except Exception:
            db.rollback()
            raise

def database_records(db, sort='name'):
    records = []
    contact_id = select(Contact.id).where(Contact.email == FounderEmail.address).limit(1).correlate(FounderEmail).scalar_subquery()
    latest_draft = select(Draft.id).join(Contact, Contact.id == Draft.contact_id).where(Contact.email == FounderEmail.address).order_by(Draft.id.desc()).limit(1).correlate(FounderEmail).scalar_subquery()
    order = (FounderEmail.identity_accuracy_score.desc(), FounderEmail.deliverability_score.desc()) if sort == 'rank' else ()
    query = select(Company, Founder, FounderEmail, Draft, contact_id.label('contact_id')).join(Founder, Founder.company_id == Company.id).join(FounderEmail, FounderEmail.founder_id == Founder.id).outerjoin(Draft, Draft.id == latest_draft).where(FounderEmail.active.is_(True)).order_by(*order, Company.name, Founder.name, FounderEmail.address, FounderEmail.id)
    for company, founder, email, draft, linked_contact_id in db.execute(query):
        records.append({'id': email.id, 'contact_id': linked_contact_id, 'company_name': company.name, 'founder_name': founder.name, 'email_address': email.address, 'deliverability_score': float(email.deliverability_score), 'identity_accuracy_score': float(email.identity_accuracy_score), 'email_draft': {'id': draft.id, 'subject': draft.subject, 'body': draft.body} if draft else None})
    return records

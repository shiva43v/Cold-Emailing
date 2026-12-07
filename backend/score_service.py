"""Persist scores calculated from the stored verification evidence."""
from collections import defaultdict
from decimal import Decimal
from sqlalchemy import event, or_, select, update
from sqlalchemy.orm import Session
from models import FounderEmail, DeliverabilityCheck, IdentityEvidence
from verification import calculate_scores


def recalculate_scores(db, email_ids):
    ids = set(email_ids)
    if not ids:
        return
    checks = defaultdict(list)
    evidence = defaultdict(list)
    for row in db.scalars(select(DeliverabilityCheck).where(DeliverabilityCheck.email_id.in_(ids))):
        checks[row.email_id].append({'provider': row.provider, 'status': row.status})
    for row in db.scalars(select(IdentityEvidence).where(IdentityEvidence.email_id.in_(ids))):
        evidence[row.email_id].append({'source_type': row.source_type, 'status': row.status, 'supports': row.supports})
    for email_id in ids:
        delivery, identity = calculate_scores({'deliverability': {'checks': checks[email_id]}, 'identity_accuracy': {'evidence': evidence[email_id]}})
        delivery, identity = Decimal(str(delivery)), Decimal(str(identity))
        db.execute(update(FounderEmail).where(FounderEmail.id == email_id, or_(FounderEmail.deliverability_score != delivery, FounderEmail.identity_accuracy_score != identity)).values(deliverability_score=delivery, identity_accuracy_score=identity))


@event.listens_for(Session, 'before_flush')
def collect_changed_evidence(session, flush_context, instances):
    ids = session.info.setdefault('score_recalculation_ids', set())
    for item in session.new.union(session.dirty).union(session.deleted):
        if isinstance(item, (DeliverabilityCheck, IdentityEvidence)) and item.email_id is not None:
            ids.add(item.email_id)


@event.listens_for(Session, 'after_flush_postexec')
def update_changed_scores(session, flush_context):
    ids = session.info.pop('score_recalculation_ids', set())
    recalculate_scores(session, ids)

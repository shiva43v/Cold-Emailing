"""Load user-supplied verification evidence and calculate independent scores."""
PROVIDERS = ('hunter', 'zerobounce', 'neverbounce')
CRITERIA = (
    'company_website',
    'linkedin',
    'public_interview_or_article',
)


def normalized(value):
    return value.strip().lower().replace(' ', '').replace('_', '') if isinstance(value, str) else ''


def calculate_scores(email):
    """Missing providers and evidence receive zero; each criterion counts once."""
    email = email if isinstance(email, dict) else {}
    delivery = email.get('deliverability')
    checks = delivery.get('checks', []) if isinstance(delivery, dict) else []
    checks = checks if isinstance(checks, list) else []
    # One provider is counted at most once. Conflicting duplicate results are
    # treated as unverified until the source data is corrected.
    statuses = {provider: [] for provider in PROVIDERS}
    for check in checks:
        if isinstance(check, dict) and normalized(check.get('provider')) in statuses:
            statuses[normalized(check.get('provider'))].append(normalized(check.get('status')))
    valid_count = sum(bool(values) and all(value == 'valid' for value in values) for values in statuses.values())

    identity = email.get('identity_accuracy')
    evidence = identity.get('evidence', []) if isinstance(identity, dict) else []
    evidence = evidence if isinstance(evidence, list) else []
    matched_sources = sum(any(isinstance(item, dict) and item.get('source_type') == source
                              and normalized(item.get('status')) in ('found', 'verified')
                              for item in evidence) for source in CRITERIA)
    return round(valid_count * 100 / len(PROVIDERS), 2), round(matched_sources * 100 / len(CRITERIA), 2)

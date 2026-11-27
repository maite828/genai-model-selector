"""Versioned local policy. Findings contain rule IDs and counts, never matched text."""
import hashlib
import json
import re

VERSION = 'privacy-rules-v2'
# Conservative signals, not validated probabilities or a complete PII detector.
RULES = (
    ('email', r'[\w.+-]+@[\w.-]+\.[a-z]{2,}'),
    ('dni', r'\b\d{8}[A-Za-z]\b'),
    ('nie', r'\b[XYZ]\d{7}[A-Za-z]\b'),
    ('spanish_iban', r'\bES\d{2}(?:[ -]?\d{4}){5}\b'),
    ('spanish_phone', r'(?<!\w)(?:\+34[ .-]?)?[6789](?:[ .-]?\d){8}(?!\w)'),
    ('health_context', r'\b(?:paciente|diagn[oó]stico|historia cl[ií]nica|informe m[eé]dico)\b'),
    ('credential_context', r'\b(?:contrase[nñ]a|clave de acceso|api[ _-]?key|token de acceso)\b'),
    ('credential_pattern', r'\b(?:gsk_[A-Za-z0-9]{16,}|sk-[A-Za-z0-9_-]{16,})\b'),
    ('confidential_context', r'\b(?:confidencial|datos internos|n[oó]mina|expediente personal)\b'),
)
POLICY_SHA256 = hashlib.sha256(json.dumps(
    {'version': VERSION, 'rules': RULES, 'restricted_labels': ['internal','sensitive'],
     'requires_remote_opt_in': True}, ensure_ascii=False, sort_keys=True).encode()).hexdigest()
COMPILED = tuple((name, re.compile(pattern, re.I)) for name, pattern in RULES)


def inspect_privacy(prompt, privacy, allow_remote):
    findings = [{'rule': name, 'count': len(list(pattern.finditer(prompt)))}
                for name, pattern in COMPILED if pattern.search(prompt)]
    reasons = []
    if privacy != 'public': reasons.append('declared_restricted')
    if findings: reasons.append('local_sensitive_signal')
    if not allow_remote: reasons.append('remote_not_authorized')
    return {'policy_version': VERSION, 'policy_sha256': POLICY_SHA256,
            'sensitive_signal': bool(findings), 'findings': findings,
            'local_only': bool(reasons), 'restriction_reasons': reasons,
            'detector_kind': 'conservative_local_rules', 'confidence': None}

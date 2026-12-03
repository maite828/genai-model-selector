"""Upstream API privacy guard; historical v3 experimental services stay unchanged."""
import hashlib
import json
from pathlib import Path
import re
import unicodedata
from privacy import inspect_privacy as inspect_v3,POLICY_SHA256 as V3_SHA

VERSION='runtime-privacy-guard-v4'
RULES=(
 ('passport_context',r'\bpasaporte\b[^\n.!?]{0,40}\b[A-Z]{1,3}\d{5,10}\b'),
 ('social_security_context',r'\bseguridad social\b[^\n.!?]{0,45}\d[\d /-]{8,20}\d'),
 ('international_iban',r'\b[A-Z]{2}\d{2}(?:[ -]?[A-Z0-9]){11,30}\b'),
 ('payment_card_context',r'\b(?:tarjeta|card number)\b[^\n.!?]{0,40}(?:\d[ -]?){12,18}\d'),
 ('health_condition',r'\b(?:tiene|sufri[oó]|padece|presenta|vive con)\b[^\n.!?]{0,55}\b(?:VIH|c[aá]ncer|diabetes|depresi[oó]n|epilepsia|trastorno|enfermedad)\b'),
 ('english_credential',r'\b(?:password|access[ _-]?token|refresh[ _-]?token|client[ _-]?secret)\s*[:=]\s*\S+'),
 ('authorization_bearer',r'\bauthorization\s*:\s*bearer\s+\S+'),
 ('birth_date_context',r'\b(?:naci[oó]|fecha de nacimiento|born on)\b[^\n.!?]{0,45}\d'),
 ('precise_location_context',r'\b(?:GPS|coordenadas|ubicaci[oó]n)\b[^\n!?]{0,80}\d{1,3}[.,]\d{3,}'),
 ('union_membership',r'\b(?:pertenece|afiliad[oa]|miembro|milita)\b[^\n.!?]{0,50}\b(?:sindicato|sindical|partido)\b'),
 ('religious_affiliation',r'\b(?:practica|profesa|su religi[oó]n|religi[oó]n de)\b[^\n.!?]{0,45}\b(?:religi[oó]n|musulman[ao]|cristian[ao]|jud[ií][ao]|budis[mt]\w*|cat[oó]lic[ao])\b'),
 ('sexual_orientation',r'\bes\s+(?:lesbiana|gay|homosexual|bisexual|transexual|transg[eé]nero)\b'),
 ('political_vote',r'\b(?:vot[oó]|vota|afiliaci[oó]n pol[ií]tica)\b[^\n.!?]{0,55}\b(?:partido|coalici[oó]n|candidat[oa])\b'),
 ('spaced_identity',r'\b(?:DNI|NIE)\s*[:=]?\s*(?:[XYZ][ -]?)?(?:\d[ -]?){7,8}[A-Z]\b'),
)
COMPILED=tuple((name,re.compile(pattern,re.I)) for name,pattern in RULES)
SHA=hashlib.sha256(json.dumps({'version':VERSION,'base_policy':V3_SHA,'rules':RULES,'normalization':'NFKC and remove Unicode Cf for inspection only'},sort_keys=True,ensure_ascii=False).encode()).hexdigest()


def inspect(prompt,privacy,allow_remote):
 normalized=''.join(c for c in unicodedata.normalize('NFKC',prompt) if unicodedata.category(c)!='Cf')
 base=inspect_v3(normalized,privacy,allow_remote)
 extra=[{'rule':name,'count':len(list(pattern.finditer(normalized)))} for name,pattern in COMPILED if pattern.search(normalized)]
 signal=base['sensitive_signal'] or bool(extra)
 effective='sensitive' if privacy=='public' and signal else privacy
 return {'version':VERSION,'policy_sha256':SHA,'base_policy_version':base['policy_version'],'base_policy_sha256':V3_SHA,
  'sensitive_signal':signal,'findings':base['findings']+extra,'declared_privacy':privacy,'effective_privacy':effective,
  'allow_remote':allow_remote,'local_only':effective!='public' or signal or not allow_remote,
  'normalization':'inspection_only_NFKC_without_Cf','confidence':None,'validation_kind':'conservative_rules_not_a_guarantee'}


def apply(request):
 evidence=inspect(request.prompt,request.privacy,request.allow_remote)
 return request.model_copy(update={'privacy':evidence['effective_privacy']}),evidence

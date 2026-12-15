"""Versioned official text snapshots and conservative, source-linked reading assistance."""
from datetime import date
import hashlib
import json
from pathlib import Path
import re

DEFAULT_CORPUS = Path(__file__).resolve().parents[2] / 'knowledge/statutes/derived/v3'


class StatutoryCorpus:
    def __init__(self, path: Path = DEFAULT_CORPUS):
        self.path = Path(path)
        self.records = {}
        self.manifest = None
        if not (self.path / 'manifest.json').exists():
            return
        self.manifest = json.loads((self.path / 'manifest.json').read_text())
        raw = (self.path / 'statutes.jsonl').read_bytes()
        if hashlib.sha256(raw).hexdigest() != self.manifest['corpus_sha256']:
            raise ValueError('Statutory corpus checksum mismatch; rebuild from official sources')
        source_hashes = {s['sha256'] for s in self.manifest['sources']}
        for line in raw.splitlines():
            record = json.loads(line)
            key = (record['code'], record['section'])
            if key in self.records or record['source_sha256'] not in source_hashes:
                raise ValueError('Duplicate statutory identifier or unregistered source')
            if hashlib.sha256(record['text'].encode()).hexdigest() != record['text_sha256']:
                raise ValueError('Statutory text checksum mismatch')
            self.records[key] = record

    def status(self):
        return self.manifest or {'version': None, 'available': False, 'reason': 'Local official corpus has not been built; run scripts/build_statutory_corpus.py --download'}

    def get(self, code, section):
        return self.records.get((code.upper(), section.upper()))


def temporal_status(record: dict, event_date: str | None):
    """Annotate, never silently infer applicable law or suppress historical source text."""
    if event_date:
        date.fromisoformat(event_date)  # invalid dates must not silently become unknown
    marker = record.get('legislative_marker')
    if marker in {'omitted', 'repealed'}:
        status = 'OMITTED_OR_REPEALED_IN_SOURCE_SNAPSHOT'
    elif record['code'] == 'BNS' and record['section'].split('(')[0] == '106':
        status = 'SUBSECTION_106_2_COMMENCEMENT_UNRESOLVED'
    elif not event_date:
        status = 'EVENT_DATE_REQUIRED'
    elif record['code'] == 'BNS' and event_date < '2024-07-01':
        status = 'BEFORE_BNS_COMMENCEMENT'
    elif record['code'] == 'IPC':
        status = 'HISTORICAL_IPC_REFERENCE_REVIEW_SAVINGS' if event_date >= '2024-07-01' else 'HISTORICAL_SNAPSHOT_VERSION_REVIEW_REQUIRED'
    else:
        status = 'BNS_ENACTED_REFERENCE_LATER_AMENDMENTS_UNVERIFIED'
    return {'status': status, 'event_date': event_date, 'legal_determination': False,
            'review_required': True, 'note': record.get('temporal_caveat', 'Qualified review required')}


# Discovery cues are not a complete statutory rule set and never approve applicability.
CUES = [
    ('consent', r'\bconsent\b', r'\b(?:consent(?:ed)?|permission|agree(?:d)?)\b', 'What, if anything, was agreed or permitted, and by whom?'),
    ('intention', r'\b(?:intention|intent|intentionally)\b', r'\b(?:intended|intentionally|deliberately|accidentally)\b', 'What was said or done that describes the person’s intention, if known?'),
    ('dishonesty', r'\bdishonestly\b', r'\b(?:dishonest\w*|deceiv\w*|lied|stole|stolen)\b', 'What was represented or agreed, and what happened afterwards?'),
    ('force', r'\bforce\b', r'\b(?:force\w*|pushed|hit|struck|grabbed)\b', 'What physical action, if any, is alleged?'),
    ('threat', r'\b(?:threat|threatens|intimidation)\b', r'\b(?:threat\w*|intimidat\w*)\b', 'What words or actions were used, if you can recall them?'),
    ('injury', r'\b(?:hurt|injury|injuries)\b', r'\b(?:hurt|injur\w*|bleeding|wound\w*)\b', 'What harm, if any, is reported, and what information supports it?'),
    ('property', r'\bproperty\b', r'\b(?:property|phone|money|jewell?ery|wallet|vehicle)\b', 'What item or property was involved, and who possessed it?'),
]


def assess_reading(record: dict, narrative: str, event_date: str | None = None):
    hints = []
    for key, statutory_pattern, allegation_pattern, question in CUES:
        source = re.search(statutory_pattern, record['text'], re.I)
        if not source:
            continue
        evidence = []
        for match in re.finditer(allegation_pattern, narrative, re.I):
            prefix = narrative[max(0, match.start()-45):match.start()]
            # Restrict negation scope to the same clause to avoid denying later allegations.
            prefix = re.split(r'[.!?;,\n]|\bbut\b', prefix, flags=re.I)[-1]
            uncertain = bool(re.search(r'\b(?:perhaps|maybe|unsure|not sure|might|may)\b', prefix, re.I))
            negated = bool(re.search(r"\b(?:not|never|no|without|didn’t|didn't|wasn’t|wasn't)\b", prefix, re.I))
            evidence.append({'start':match.start(),'end':match.end(),'text':match[0],
                             'value':'UNKNOWN' if uncertain else 'CONTRADICTED_BY_AVAILABLE_INFORMATION' if negated else 'SUPPORTED_BY_ALLEGATION'})
        states = {e['value'] for e in evidence}
        value = 'REQUIRES_QUALIFIED_INTERPRETATION' if len(states-{'UNKNOWN'}) > 1 else next(iter(states)) if len(states)==1 else 'UNKNOWN'
        hints.append({'key':key,'status':value,'evidence':evidence,'source_span':{'start':source.start(),'end':source.end(),'text':source[0]},
                      'question':question,'review_status':'unreviewed_lexical_reading_hint',
                      'interpretation':'Mention or denial of a concept is not satisfaction or negation of a complete statutory element.'})
    return {'code':record['code'],'section':record['section'],'source_reference':record['source_reference'],
            'reading_hints':hints,'missing_information':[h['key'] for h in hints if h['status']=='UNKNOWN'],
            'exceptions':[c for c in record.get('components',[]) if c['kind']=='exception'][:5],
            'exception_assessment':'UNKNOWN_REQUIRES_QUALIFIED_REVIEW', 'temporal':temporal_status(record,event_date),
            'legal_applicability':'NOT_DETERMINED','qualified_approval':False}

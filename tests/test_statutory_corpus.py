"""Engineering fixtures and checks on acquired text; no qualified legal validation."""
import hashlib
import json
from pathlib import Path
import pytest
from scripts.build_statutory_corpus import arrangement, section_boundaries
from services.intelligence.statutes import StatutoryCorpus, assess_reading, temporal_status
from services.intelligence.retrieval import StatutoryRetriever

MAPPING=Path('knowledge/mappings/ipc_bns_mapping.csv')


def test_arrangement_and_section_boundaries_preserve_inserted_identifiers():
    # Explicitly synthetic parser fixture, not legal source content.
    text='ARRANGEMENT OF SECTIONS\n1. Synthetic first.\n\f2A.Second fixture.\n2-I.Third fixture.\nACT NO. 45\n1. Synthetic first.—text\n\f[2A. Second fixture.—text\n[2-I Third fixture.—text'
    titles=arrangement(text,'IPC')
    found,missing=section_boundaries(text,titles,'IPC')
    assert list(titles)==['1','2A','2I']
    assert [r[0] for r in found]==list(titles) and not missing


def test_corpus_integrity_rejects_tampering(tmp_path):
    (tmp_path/'manifest.json').write_text(json.dumps({'corpus_sha256':'not-the-file-sha'}))
    (tmp_path/'statutes.jsonl').write_text('{}')
    with pytest.raises(ValueError,match='checksum'):StatutoryCorpus(tmp_path)


@pytest.fixture(scope='module')
def corpus():
    c=StatutoryCorpus()
    if not c.records:pytest.skip('Official local-only corpus not acquired in source-only CI')
    return c


def test_official_arrangement_coverage_and_mapping_resolution(corpus):
    assert len([r for r in corpus.records if r[0]=='IPC'])==575
    assert {s for c,s in corpus.records if c=='BNS'}==set(map(str,range(1,359)))
    assert {str(n) for n in range(1,512)}.issubset({s for c,s in corpus.records if c=='IPC'})
    assert corpus.manifest['mapping']['preserved_candidate_pairs']==505
    assert corpus.manifest['mapping']['pairs_with_both_texts']==505
    assert corpus.manifest['mapping']['qualified_approvals']==0


def test_component_offsets_citations_and_pages_match_sources(corpus):
    sources={s['id']:s for s in corpus.manifest['sources']}
    for record in corpus.records.values():
        assert record['source_reference'].startswith(sources[record['source_id']]['url']+'#page=')
        assert record['text_sha256']==hashlib.sha256(record['text'].encode()).hexdigest()
        assert 1<=record['source_pages'][0]<=record['source_pages'][1]<=sources[record['source_id']]['pdf_pages']
        assert '#page=' in record['title_source_reference']
        assert record['arrangement_source_sha256'] in {s['sha256'] for s in sources.values()}
        for c in record['components']:
            assert record['text'][c['start']:c['end']]==c['text']
            assert c['review_status']=='machine_extracted_unreviewed'
        for ref in record['cross_references']:
            assert record['text'][ref['start']:ref['end']]==ref['verbatim']


def test_omissions_definitions_exceptions_and_repeal_are_retained(corpus):
    assert corpus.get('IPC','13')['legislative_marker']=='omitted'
    assert corpus.get('IPC','15')['legislative_marker']=='repealed'
    assert 'the indian penal code' in corpus.get('BNS','358')['text'].lower()
    assert any(c['kind']=='exception' for c in corpus.get('IPC','300')['components'])
    assert any(c['kind']=='definition' for c in corpus.get('BNS','2')['components'])
    delayed=next(c for c in corpus.get('BNS','106')['components'] if c['kind']=='subsection' and c['identifier']=='2')
    assert delayed['effective_date'] is None and 'excluded' in delayed['commencement_status']
    assert {'1','2'}=={c['identifier'] for c in corpus.get('BNS','106')['components'] if c['kind']=='subsection'}


def test_bns_retrieval_outside_classifier_and_temporal_limits(corpus):
    retriever=StatutoryRetriever(MAPPING)
    result=retriever.search('BNS 358',code='BNS',limit=1)[0]
    assert result['section']=='358'
    assert retriever.search('IPC 52A',code='IPC',limit=1)[0]['section']=='52A'
    assert retriever.verify_citation(result['document_id'],result['source_reference'])
    assert not retriever.verify_citation(result['document_id'],result['source_reference'].split('#')[0])
    assert temporal_status(corpus.get('BNS','303'),'2024-06-30')['status']=='BEFORE_BNS_COMMENCEMENT'
    assert temporal_status(corpus.get('BNS','106'),'2026-01-01')['status']=='SUBSECTION_106_2_COMMENCEMENT_UNRESOLVED'
    assert temporal_status(corpus.get('BNS','303'),None)['status']=='EVENT_DATE_REQUIRED'
    with pytest.raises(ValueError):retriever.search('theft',event_date='2024-99-32')


def test_reading_hints_preserve_negation_unknown_and_ambiguity(corpus):
    r=corpus.get('BNS','351')
    denied=assess_reading(r,'The person did not threaten anyone.')
    hint=next(h for h in denied['reading_hints'] if h['key']=='threat')
    assert hint['status']=='CONTRADICTED_BY_AVAILABLE_INFORMATION'
    mixed=assess_reading(r,'He threatened me. He did not threaten me.')
    assert next(h for h in mixed['reading_hints'] if h['key']=='threat')['status']=='REQUIRES_QUALIFIED_INTERPRETATION'
    unclear=assess_reading(r,'Perhaps he threatened someone.')
    assert next(h for h in unclear['reading_hints'] if h['key']=='threat')['status']=='UNKNOWN'
    empty=assess_reading(r,'No details are available.')
    assert all(h['status']=='UNKNOWN' for h in empty['reading_hints'])
    assert not empty['qualified_approval'] and empty['legal_applicability']=='NOT_DETERMINED'

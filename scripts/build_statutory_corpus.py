#!/usr/bin/env python3
"""Extract versioned, page-traceable official statutory snapshots; no legal approvals."""
import argparse
from bisect import bisect_right
import difflib
import hashlib
import json
from pathlib import Path
import re
import shutil
import subprocess
import sys
from datetime import datetime, timezone
import urllib.request

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))


def digest(data):
    return hashlib.sha256(data).hexdigest()


def pdf_text(path):
    if shutil.which('pdftotext'):
        return subprocess.check_output(['pdftotext', '-layout', str(path), '-'], text=True), 'poppler-layout'
    from pypdf import PdfReader
    return '\f'.join(p.extract_text() or '' for p in PdfReader(path).pages), 'pypdf'


def norm(value):
    return re.sub('[^a-z0-9]', '', value.lower())


def arrangement(text, code):
    start = text.index('ARRANGEMENT OF SECTIONS')
    end = text.index('ACT NO. 45', start) if code == 'IPC' else re.search(r'^\s*358\.\s+Repeal and savings[^\n]*', text[start:], re.M).end() + start
    index_text = text[start:end]
    matches = list(re.finditer(r'^[ \t\f]*(\d+(?:-?[A-Z]+)?)\.[ \t]*([^\n]+)', index_text, re.M))
    entries = {}
    for i, match in enumerate(matches):
        continuation = index_text[match.end():matches[i+1].start() if i+1 < len(matches) else len(index_text)]
        lines = [match[2].strip()]
        for line in continuation.splitlines():
            line = line.strip()
            if not line:
                continue
            if line.startswith(('CHAPTER', 'SECTION', 'Of ', 'HomePage', 'THE ', 'PREAMBLE')) or line.isupper() or line.isdigit():
                break
            lines.append(line)
        entries[match[1].replace('-', '')] = ' '.join(lines).strip()
    return entries


def chapter_index(text, code):
    start=text.index('ARRANGEMENT OF SECTIONS')
    end=text.index('ACT NO. 45',start) if code=='IPC' else re.search(r'^\s*358\.\s+Repeal and savings[^\n]*',text[start:],re.M).end()+start
    index=text[start:end];chapters=list(re.finditer(r'CHAPTER\s+([IVX]+)[ \t]*\n[ \t]*([^\n]+)',index));result={}
    for section in re.finditer(r'^[ \t\f]*(\d+(?:-?[A-Z]+)?)\.[ \t]*',index,re.M):
        prior=[c for c in chapters if c.start()<section.start()]
        if prior:result[section[1].replace('-','')]={'identifier':prior[-1][1],'title':prior[-1][2].strip(),'source_page':text[:start+prior[-1].start()].count('\f')+1,'arrangement_section_page':text[:start+section.start()].count('\f')+1}
    return result


def section_boundaries(text, titles, code):
    if code == 'IPC':
        start = text.index('ACT NO. 45')
        pattern = r'^[ \t\f]*(?:\d*\[[ \t]*)?(\d+(?:-?[A-Z]+)?)(?:\.[ \t]*|[ \t]+)([^\n]+)'
    else:
        start = 0
        pattern = r'^[ \t\f]*(\d+)\.[ \t]*([^\n]*)'
    cursor = start
    found, missing = [], []
    candidates = list(re.finditer(pattern, text, re.M))
    for section, title in titles.items():
        choices = []
        for match in candidates:
            if match.start() < cursor or match[1].replace('-', '') != section:
                continue
            if code == 'IPC':
                a, b = norm(title.split('.')[0]), norm(match[2])
                score = difflib.SequenceMatcher(None, a[:35], b[:min(35,len(a))]).ratio()
                matches_title = b.startswith(a[:min(10, len(a))]) or score > .66
                removed = ('omitted' in a or 'repealed' in a) and ('[' in match[2] or 'rep.' in match[2].lower())
                if not (matches_title or removed):
                    continue
            choices.append(match)
        if not choices:
            missing.append(section)
            continue
        match = choices[0]
        found.append((section, match.start()))
        cursor = match.end()
    return found, missing


def extract_components(text):
    # These are verbatim text spans, not inferred legal requirements or approved rules.
    result = []
    patterns = {
        'subsection': r'(?:^|\n)\s*(?:\d*\[\s*)?\((\d+)\)|(?:\.—|\.\s*)\s*\((\d+)\)',
        'clause': r'(?:^|\n)\s*\(([a-z]+)\)',
        'exception': r'\bException(?:\s+\d+)?\s*[.\-—–:]|\bProvided\s+(?:further\s+)?that\b',
        'explanation': r'\bExplanation(?:\s+[IVX\d]+)?\s*[.\-—–:]',
        'illustration': r'\bIllustrations?\s*[.\-—–:]?',
        'definition': r'[“"].{1,120}?[”"]\s+(?:means|includes|denotes)\b',
        'punishment': r'\bshall\s+(?:also\s+)?be\s+(?:liable|punished|punishable)\b',
        'condition': r'\b(?:Whoever|unless|if|without|with the intention|with intent|knowing|dishonestly|fraudulently)\b',
        'amendment_note': r'\b(?:Subs\.|Ins\.|Omitted by|Rep\. by|STATE AMENDMENT|w\.e\.f\.)',
    }
    for kind, pattern in patterns.items():
        matches = list(re.finditer(pattern, text, re.I if kind not in {'subsection','clause'} else re.M))
        for i, match in enumerate(matches):
            # Limit a literal excerpt to the paragraph/clause; full text is always preserved.
            newline = text.find('\n\n', match.end())
            end = min(len(text), match.start()+1000, newline if newline >= 0 else len(text))
            identifier = next((g for g in match.groups() if g), None)
            result.append({'kind': kind, 'identifier': identifier, 'start': match.start(), 'end': end,
                           'text': text[match.start():end], 'review_status': 'machine_extracted_unreviewed', 'scope':'literal_excerpt_not_certified_complete_element'})
    return sorted(result, key=lambda item:(item['start'],item['kind']))


def extract_records(text, titles, source, code, chapters=None, arrangement_source=None):
    found, missing = section_boundaries(text, titles, code)
    pages = [m.start() for m in re.finditer('\f', text)]
    records = []
    for index, (section, start) in enumerate(found):
        end = found[index+1][1] if index+1 < len(found) else len(text)
        block = text[start:end].strip()
        # Offsets in source text refer to block_start after trimming whitespace.
        block_start = start + len(text[start:end]) - len(text[start:end].lstrip())
        page_start = bisect_right(pages, block_start)+1
        page_end = bisect_right(pages, max(block_start, block_start+len(block)-1))+1
        title = titles[section]
        removed = 'omitted' if 'omitted' in title.lower() else 'repealed' if 'repealed' in title.lower() else 'text_present'
        components = extract_components(block)
        chapter=(chapters or {}).get(section)
        title_source=arrangement_source or source
        if chapter and 'EXCEPTION' in chapter['title']:
            components.append({'kind':'exception_provision','identifier':section,'start':0,'end':len(block),'text':block,'review_status':'machine_extracted_unreviewed'})
        for component in components:
            component['source_pages'] = [bisect_right(pages,block_start+component['start'])+1, bisect_right(pages,block_start+component['end']-1)+1]
        references = []
        for m in re.finditer(r'\bsections?\s+(\d+[A-Z]*)(?:\s*(?:,|and|or|to)\s*(\d+[A-Z]*))*',block,re.I):
            references.append({'verbatim':m[0], 'targets':re.findall(r'\b\d+[A-Z]*\b',m[0]), 'start':m.start(),'end':m.end(), 'resolution':'unreviewed: may refer to another Act or editorial note'})
        if code=='BNS' and section=='106':
            for component in components:
                if component['kind']=='subsection':
                    component['commencement_status']='excluded_by_acquired_notification_later_status_unverified' if component['identifier']=='2' else 'commenced_under_SO_850_E'
                    component['effective_date']=None if component['identifier']=='2' else '2024-07-01'
        records.append({'document_id':f'{code}:{section}:snapshot-v3', 'code':code,'section':section,'title':title,
                        'text':block,'chapter':chapter,'title_source_reference':title_source['url']+'#page='+str(chapter['arrangement_section_page'] if chapter else 1),'chapter_source_reference':title_source['url']+'#page='+str(chapter['source_page'] if chapter else 1),'arrangement_source_sha256':title_source['sha256'],'text_sha256':digest(block.encode()),'source_id':source['id'],
                        'source_reference':source['url']+f'#page={page_start}','source_url':source['url'],
                        'source_pages':[page_start,page_end],'source_sha256':source['sha256'],
                        'extraction_method':'pypdf-default' if code=='BNS' else source['extractor'],
                        'version':'enacted-2023-12-25' if code=='BNS' else 'historical-consolidation-asof-unverified',
                        'text_status':'extracted_source_span' if (index+1==len(found) or found[index+1][0] not in missing) else 'partial',
                        'legislative_marker':removed,'review_status':'machine_extracted_unreviewed','components':components,
                        'cross_references':references,'effective_date':'2024-07-01' if code=='BNS' else None,
                        'temporal_caveat':'BNS 106(2) excluded from acquired commencement notification; later status unverified' if code=='BNS' and section=='106' else 'Later amendments, judicial effects and state variations not certified',
                        'extraction_caveat':'Source span may include page headers, marginal titles and editorial amendment notes; not a legally certified transcription.'})
    return records, missing


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--download',action='store_true',help='Download only missing configured official sources, with bounded attempts')
    args=parser.parse_args()
    catalog=json.loads((ROOT/'configs/statutory_sources.json').read_text());sources=[];texts={}
    target=ROOT/'knowledge/statutes/derived/v3';target.mkdir(parents=True,exist_ok=True)
    for item in catalog['sources']:
        path=ROOT/'knowledge/statutes/official'/item['file']
        if not path.exists() and args.download:
            try:
                with urllib.request.urlopen(urllib.request.Request(item['url'],headers={'User-Agent':'LawGuard-research/3.0'}),timeout=25) as r:data=r.read(10_000_000)
                if path.suffix=='.pdf' and not data.startswith(b'%PDF'):raise ValueError('Not a PDF')
                path.parent.mkdir(parents=True,exist_ok=True);path.write_bytes(data)
            except Exception as exc:print('Source unavailable:',item['id'],type(exc).__name__)
        if not path.exists():raise SystemExit('Missing official source: '+str(path))
        source={**item,'sha256':digest(path.read_bytes()),'bytes':path.stat().st_size}
        if path.suffix=='.pdf':
            texts[item['id']],method=pdf_text(path);source['extractor']=method;source['pdf_pages']=len(texts[item['id']].rstrip('\f').split('\f'))
            (target/(item['id']+'.txt')).write_text(texts[item['id']])
        sources.append(source)
    by_id={s['id']:s for s in sources}
    by_id['bns_gazette']['primary_section_extractor']='pypdf-default'
    by_id['bns_gazette']['extractor_note']='Poppler cache is auxiliary; section bodies use pypdf reading order to avoid layout margin-number loss'
    ipc_titles=arrangement(texts['ipc_aphc'],'IPC');bns_titles=arrangement(texts['bns_compendium'],'BNS')
    # Gazette is the primary BNS enactment; arrangement comes from the NCRB compendium.
    from pypdf import PdfReader
    gazette_cache=target/'bns_extraction_source.txt'; cache_key=target/'bns_extraction_source.sha256'
    if gazette_cache.exists() and cache_key.exists() and cache_key.read_text()==by_id['bns_gazette']['sha256']:
        gazette=gazette_cache.read_text()
    else:
        gazette='\f'.join(p.extract_text() or '' for p in PdfReader(ROOT/'knowledge/statutes/official'/by_id['bns_gazette']['file']).pages)
        gazette_cache.write_text(gazette);cache_key.write_text(by_id['bns_gazette']['sha256'])
    records=[];coverage={}
    for code,body,titles,source in [('IPC',texts['ipc_aphc'],ipc_titles,by_id['ipc_aphc']),('BNS',gazette,bns_titles,by_id['bns_gazette'])]:
        rows,missing=extract_records(body,titles,source,code,chapter_index(texts['ipc_aphc'] if code=='IPC' else texts['bns_compendium'],code),by_id['ipc_aphc'] if code=='IPC' else by_id['bns_compendium'])
        if missing:raise RuntimeError(code+' extraction missing arranged identifiers: '+','.join(missing))
        records+=rows
        body_path=target/(code.lower()+'_extraction_source.txt');body_path.write_text(body)
        coverage[code]={'arrangement_identifiers':len(titles),'extracted_sections':len(rows),'missing_sections':missing,'arrangement_complete_spans':len(rows) if not missing else 0,'partial_or_unverified_boundaries':len(rows) if missing else 0,
          'subsection_identifiers':sum(len({c['identifier'] for c in r['components'] if c['kind']=='subsection'}) for r in rows),
          'chapter_classified_sections':sum(bool(r['chapter']) for r in rows),
          'component_counts':{k:sum(c['kind']==k for r in rows for c in r['components']) for k in ['subsection','clause','exception','explanation','illustration','definition','punishment','condition','amendment_note','exception_provision']},
          'omitted_or_repealed':[r['section'] for r in rows if r['legislative_marker']!='text_present'],
          'cross_reference_mentions':sum(len(r['cross_references']) for r in rows),'duplicate_ids':len(rows)-len({r['section'] for r in rows})}
    older_titles=arrangement(texts['ipc_uppolice_older'],'IPC')
    older_rows,older_missing=extract_records(texts['ipc_uppolice_older'],older_titles,by_id['ipc_uppolice_older'],'IPC',chapter_index(texts['ipc_uppolice_older'],'IPC'))
    for row in older_rows: row['version']='historical-uppolice-older-asof-unverified';row['document_id']='IPC:'+row['section']+':older-snapshot-v3'
    with (target/'ipc_older_statutes.jsonl').open('w') as f:
        for record in older_rows:f.write(json.dumps(record,ensure_ascii=False)+'\n')
    if set(bns_titles)!=set(map(str,range(1,359))):raise RuntimeError('BNS arrangement is incomplete')
    with (target/'statutes.jsonl').open('w') as f:
        for record in records:f.write(json.dumps(record,ensure_ascii=False)+'\n')
    # Preserve every original mapping; add audit fields without altering candidate relationships.
    import pandas as pd
    frame=pd.read_csv(ROOT/'knowledge/mappings/ipc_bns_mapping.csv',dtype=str).fillna('')
    ids={(r['code'],r['section']) for r in records};audits=[]
    for row in frame.to_dict('records'):
        audits.append({**row,'ipc_text_available':('IPC',row['ipc_section']) in ids,'bns_text_available':('BNS',row['bns_section']) in ids,'legal_equivalence':'not_established','review_status':'unreviewed'})
    with (target/'mapping_audit.jsonl').open('w') as f:
        for row in audits:f.write(json.dumps(row)+'\n')
    table=next(t for t in pd.read_html(ROOT/'knowledge/statutes/official/SectionTableBNS.html') if list(t.columns)==['Indian Penal Code, 1860','Bharatiya Nyaya Sanhita, 2023'])
    one_sided=[]
    for index,row in table.fillna('').iterrows():
        a,b=str(row.iloc[0]),str(row.iloc[1]);ai=re.match(r'\s*(\d+[A-Z]*)',a);bi=re.match(r'\s*(\d+[A-Z]*)',b)
        if bool(ai)!=bool(bi):one_sided.append({'ipc_source_text':a,'bns_source_text':b,'source_row':int(index)+1,'source_reference':by_id['correspondence']['url'],'status':'one_sided_official_table_entry_unreviewed','source_declared_change':'new' if re.search(r'new\s+(?:section|provision)',a+' '+b,re.I) else 'deleted' if re.search(r'delet|omitt|repeal',a+' '+b,re.I) else 'not_classified'})
    (target/'one_sided_correspondence.json').write_text(json.dumps(one_sided,indent=2))
    manifest={'version':'lawguard-statutes-v3.0.0','generated_at':datetime.now(timezone.utc).isoformat(),'sources':sources,'coverage':coverage,
      'mapping':{'preserved_candidate_pairs':len(audits),'pairs_with_both_texts':sum(r['ipc_text_available'] and r['bns_text_available'] for r in audits),'unresolved_pairs':[{'ipc':r['ipc_section'],'bns':r['bns_section']} for r in audits if not(r['ipc_text_available'] and r['bns_text_available'])],'one_sided_source_rows':len(one_sided),'qualified_approvals':0},
      'secondary_historical_version':{'code':'IPC','sections':len(older_rows),'missing_sections':older_missing,'source_id':'ipc_uppolice_older','sha256':digest((target/'ipc_older_statutes.jsonl').read_bytes())},
      'corpus_sha256':digest((target/'statutes.jsonl').read_bytes()),'redistribution':catalog['redistribution'],'legislative_status_limit':catalog['legislative_status_limit'],
      'source_arrangement_coverage_is_not_legal_completeness':True,'full_semantic_decomposition':'not_certified; components are source-linked machine-extracted spans',
      'bns_106_2':{'status':'EXCLUDED_BY_ACQUIRED_NOTIFICATION_LATER_STATUS_UNVERIFIED','notification':'S.O. 850(E), 23 February 2024','source':by_id['commencement']['url']+'#page=2','effective_date':None},
      'storage_bytes':sum(p.stat().st_size for p in target.glob('*') if p.is_file())}
    (target/'manifest.json').write_text(json.dumps(manifest,indent=2))
    (ROOT/'reports/statutes_v3_manifest.json').write_text(json.dumps(manifest,indent=2))
    print(json.dumps({'coverage':coverage,'mapping':manifest['mapping'],'corpus_sha256':manifest['corpus_sha256']},indent=2))

if __name__=='__main__':main()

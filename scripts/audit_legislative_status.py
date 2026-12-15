#!/usr/bin/env python3
"""Bounded official-status checks; absence of a retrieved notification is never proof of absence."""
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timezone
import hashlib
from html.parser import HTMLParser
import json
from pathlib import Path
import re
import urllib.parse
import urllib.request

ROOT=Path(__file__).resolve().parents[1]
URLS=['https://www.mha.gov.in/en/commoncontent/new-criminal-laws', 'https://www.indiacode.nic.in/handle/123456789/20062', 'https://www.ncrb.gov.in/uploads/SankalanPortal/Index.html', 'https://www.mha.gov.in/index.php/acts-policies']

class Links(HTMLParser):
    def __init__(self):super().__init__();self.links=[];self.href=None;self.label=[]
    def handle_starttag(self,tag,attrs):
        if tag=='a':self.href=dict(attrs).get('href');self.label=[]
    def handle_data(self,data):
        if self.href:self.label.append(data)
    def handle_endtag(self,tag):
        if tag=='a' and self.href:self.links.append((self.href,' '.join(self.label)));self.href=None

def inspect(url):
    try:
        with urllib.request.urlopen(urllib.request.Request(url,headers={'User-Agent':'LawGuard academic research/3.0'}),timeout=18) as r:raw=r.read(3_000_000);final=r.url
        html=raw.decode('utf-8',errors='replace');p=Links();p.feed(html)
        links=[{'url':urllib.parse.urljoin(final,h),'title':t.strip()} for h,t in p.links if re.search(r'106|amend|commence|nyaya|sanhita|notification',t+' '+h,re.I)]
        out=ROOT/'knowledge/statutes/official/phasea';out.mkdir(exist_ok=True)
        (out/('audit_'+hashlib.sha256(url.encode()).hexdigest()[:10]+'.html')).write_bytes(raw)
        return {'url':url,'resolved_url':final,'status':'redirected_to_home_not_legal_status' if final.rstrip('/')=='https://www.mha.gov.in' else 'downloaded','sha256':hashlib.sha256(raw).hexdigest(),'relevant_links':links}
    except Exception as exc:return {'url':url,'status':'unavailable','error':str(exc)}

if __name__=='__main__':
    with ThreadPoolExecutor(max_workers=2) as pool:attempts=list(pool.map(inspect,URLS))
    result={'checked_at':datetime.now(timezone.utc).isoformat(),'attempts':attempts,
        'verified_acquired_notification':'S.O. 850(E), 23 February 2024 excludes section 106(2) from 1 July 2024 commencement',
        'later_106_2_status':'UNVERIFIED','amendment_completeness':'NOT_CERTIFIED',
        'warning':'These bounded endpoint checks are not an exhaustive Gazette/amendment search. Do not infer current commencement from an unsuccessful search.'}
    (ROOT/'reports/statutes_v3_legislative_audit.json').write_text(json.dumps(result,indent=2));print(json.dumps(result))

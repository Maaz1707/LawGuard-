#!/usr/bin/env python3
"""Create a local-only, checksum-verified statutory recovery archive."""
import argparse
import hashlib
import json
from pathlib import Path
import zipfile

ROOT=Path(__file__).resolve().parents[1]

if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--output',type=Path,default=ROOT/'artifacts/exports/lawguard-statutes-v3.zip')
    args=parser.parse_args()
    derived=ROOT/'knowledge/statutes/derived/v3';manifest=json.loads((derived/'manifest.json').read_text())
    files=[p for p in derived.iterdir() if p.is_file()]
    for source in manifest['sources']:
        path=ROOT/'knowledge/statutes/official'/source['file']
        if hashlib.sha256(path.read_bytes()).hexdigest()!=source['sha256']:raise SystemExit('Official source hash changed: '+str(path))
        files.append(path)
    files += [ROOT/'configs/statutory_sources.json',ROOT/'knowledge/mappings/ipc_bns_mapping.csv',ROOT/'reports/statutes_v3_legislative_audit.json']
    checksums={str(p.relative_to(ROOT)):hashlib.sha256(p.read_bytes()).hexdigest() for p in files}
    args.output.parent.mkdir(parents=True,exist_ok=True)
    with zipfile.ZipFile(args.output,'w',compression=zipfile.ZIP_DEFLATED,compresslevel=3) as z:
        for path in files:z.write(path,str(path.relative_to(ROOT)))
        z.writestr('CHECKSUMS.json',json.dumps(checksums,indent=2))
    with zipfile.ZipFile(args.output) as z:
        if z.testzip():raise SystemExit('Archive integrity failed')
    print(json.dumps({'output':str(args.output),'bytes':args.output.stat().st_size,'files':len(files),'sha256':hashlib.sha256(args.output.read_bytes()).hexdigest()}))

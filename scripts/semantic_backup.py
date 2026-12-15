#!/usr/bin/env python3
"""Local experimental recovery bundles in small checksummed parts; no uploads."""
import argparse
import base64
import gzip
import hashlib
import io
import json
from pathlib import Path
import tarfile

ROOT=Path(__file__).resolve().parents[1]

class SplitWriter:
    def __init__(self,folder,limit,text_parts=False):self.text_parts=text_parts;self.folder=folder;self.limit=limit;self.parts=[];self.stream=None;self.size=0;self.hash=None
    def write(self,data):
        length=len(data)
        while data:
            if self.stream is None:
                self.name=f'backup.part{len(self.parts):03d}';self.stream=(self.folder/self.name).open('wb');self.hash=hashlib.sha256();self.size=0
            chunk=data[:self.limit-self.size];self.stream.write(chunk);self.hash.update(chunk);self.size+=len(chunk);data=data[len(chunk):]
            if self.size==self.limit:self.finish_part()
        return length
    def flush(self):
        if self.stream:self.stream.flush()
    def finish_part(self):
        if self.stream:
            self.stream.close()
            part={'file':self.name,'bytes':self.size,'sha256':self.hash.hexdigest()}
            if self.text_parts:
                path=self.folder/self.name;raw=path.read_bytes()
                if hashlib.sha256(raw).hexdigest()!=part['sha256']:raise ValueError('Export stream changed before encoding')
                encoded=base64.encodebytes(raw);name=self.name+'.b64';(self.folder/name).write_bytes(encoded)
                part={'file':name,'bytes':len(encoded),'sha256':hashlib.sha256(encoded).hexdigest(),'encoding':'base64','decoded_sha256':part['sha256'],'decoded_bytes':len(raw)}
                path.unlink()  # only this newly generated, verified temporary binary part
            self.parts.append(part);self.stream=None

class PartsReader:
    def __init__(self,folder,parts):self.folder=folder;self.parts=iter(parts);self.current=None
    def read(self,size=-1):
        output=bytearray()
        while size<0 or len(output)<size:
            if self.current is None:
                try:
                    part=next(self.parts)
                    if part.get('encoding')=='base64':
                        raw=base64.decodebytes((self.folder/part['file']).read_bytes())
                        if len(raw)!=part['decoded_bytes'] or hashlib.sha256(raw).hexdigest()!=part['decoded_sha256']:raise ValueError('Decoded backup integrity failure')
                        self.current=io.BytesIO(raw)
                    else:self.current=(self.folder/part['file']).open('rb')
                except StopIteration:break
            b=self.current.read(-1 if size<0 else size-len(output))
            if b:output.extend(b)
            else:self.current.close();self.current=None
        return bytes(output)


def build_bundle(root,files,output,part_bytes=8*1024*1024,text_parts=False):
    output.mkdir(parents=True,exist_ok=True)
    if (output/'manifest.json').exists():raise ValueError('Completed backup already exists; use a new destination')
    writer=SplitWriter(output,part_bytes,text_parts);entries={}
    with gzip.GzipFile(fileobj=writer,mode='wb',compresslevel=1,mtime=0) as compressed:
        with tarfile.open(fileobj=compressed,mode='w|') as archive:
            for path in sorted(set(files)):
                relative=path.relative_to(root);entries[str(relative)]=hashlib.sha256(path.read_bytes()).hexdigest();archive.add(path,arcname=str(relative),recursive=False)
    writer.finish_part()
    result={'format':'gzip-tar-split-v1','base_commit':'b4076a4','source':'actual experimental working files; individually hashed','parts':writer.parts,'files':entries,'privacy':'Local-only models/features/record IDs; not approved for public redistribution'}
    (output/'manifest.json').write_text(json.dumps(result,indent=2));return result


def verify_or_restore(folder,output=None,artifacts_only=False):
    manifest=json.loads((folder/'manifest.json').read_text())
    for part in manifest['parts']:
        p=folder/part['file']
        if p.name!=part['file'] or p.stat().st_size!=part['bytes'] or hashlib.sha256(p.read_bytes()).hexdigest()!=part['sha256']:raise ValueError('Backup part integrity failure')
    seen=set()
    with tarfile.open(fileobj=PartsReader(folder,manifest['parts']),mode='r|gz') as archive:
        for member in archive:
            path=Path(member.name)
            if path.is_absolute() or '..' in path.parts or not member.isfile() or member.name not in manifest['files']:raise ValueError('Unsafe/unexpected backup member')
            h=hashlib.sha256();temporary=None;stream=None
            if output and (not artifacts_only or path.parts[0]=='artifacts'):
                target=output/path
                if target.exists():
                    if hashlib.sha256(target.read_bytes()).hexdigest()!=manifest['files'][member.name]:raise ValueError('Refusing to overwrite different existing file: '+member.name)
                else:
                    target.parent.mkdir(parents=True,exist_ok=True);temporary=target.with_name(target.name+'.restore-tmp');stream=temporary.open('wb')
            source=archive.extractfile(member)
            for block in iter(lambda:source.read(1024*1024),b''):
                h.update(block)
                if stream:stream.write(block)
            if stream:stream.close()
            if h.hexdigest()!=manifest['files'][member.name]:
                if temporary:temporary.unlink(missing_ok=True)
                raise ValueError('Backup member checksum failure')
            if temporary:temporary.replace(target)
            seen.add(member.name)
    if seen!=set(manifest['files']):raise ValueError('Missing backup members')
    return {'verified_files':len(seen),'verified_parts':len(manifest['parts'])}

if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__);parser.add_argument('action',choices=['export','verify','restore']);parser.add_argument('folder',type=Path);parser.add_argument('--output',type=Path);parser.add_argument('--text-parts',action='store_true');parser.add_argument('--checkpoints-only',action='store_true');parser.add_argument('--artifacts-only',action='store_true');args=parser.parse_args()
    if args.action=='export':
        files=[]
        for name in ['v3_semantic_001','v3_semantic_002']:
            for p in (ROOT/'artifacts'/name).rglob('*'):
                if not p.is_file():continue
                relative=p.relative_to(ROOT/'artifacts'/name)
                if args.checkpoints_only and (relative.parts[0] in {'encoder','wheels','runtime_quarantine'}):continue
                if 'runtime_quarantine' in relative.parts or p.suffix in {'.onnx','.redownload','.bad','.part'}:continue
                files.append(p)
        for pattern in ['configs/semantic_v3*.json','reports/semantic_v3*','ml/training/semantic_cpu.py','scripts/train_semantic_cpu.py','scripts/semantic_backup.py','tests/test_semantic_cpu.py','LAWGUARD_V3_PROGRESS.md']:
            files.extend(p for p in ROOT.glob(pattern) if p.is_file())
        result=build_bundle(ROOT,files,args.folder,text_parts=args.text_parts);print(json.dumps({'files':len(result['files']),'parts':len(result['parts'])}))
    else:print(json.dumps(verify_or_restore(args.folder,args.output if args.action=='restore' else None,args.artifacts_only)))

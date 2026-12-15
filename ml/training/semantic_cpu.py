"""Local-only frozen multilingual embeddings and reproducible shortcut masking."""
import hashlib
import json
from pathlib import Path
import re
import shutil
import urllib.request

MASK_VERSION = 'section_references_v3_1'
NUMBER = r'\d{1,3}(?:[A-Z]{1,2})?(?:\s*\(\s*\d+\s*\))?(?![\w])'
NUMBERS = NUMBER + rf'(?:\s*(?:,|/|&|and|or|read\s+with|r\s*/\s*w|to|–|-)\s*{NUMBER})*'
CODE = r'(?:I\.?\s*P\.?\s*C\.?|Indian\s+Penal\s+Code(?:\s*,?\s*1860)?|B\.?\s*N\.?\s*S\.?)'
REFERENCE_PATTERNS = [
    re.compile(rf'\b(?:sections?|secs?\.?|u\s*/\s*s\.?)\s*{NUMBERS}(?:\s+(?:of\s+(?:the\s+)?)?{CODE})?', re.I),
    re.compile(rf'\b{CODE}\s*(?:sections?\s*)?{NUMBERS}', re.I),
    re.compile(rf'\b{NUMBERS}\s+(?:(?:of|under)\s+(?:the\s+)?)?{CODE}\b', re.I),
]


def mask_sections(text):
    for pattern in REFERENCE_PATTERNS:
        text = pattern.sub(' [LEGAL_REFERENCE] ', text)
    return re.sub(r'\s+', ' ', text).strip()


def sha256(path):
    h=hashlib.sha256()
    with Path(path).open('rb') as f:
        for block in iter(lambda:f.read(1024*1024),b''):h.update(block)
    return h.hexdigest()


def encoder_bytes(folder, expected):
    folder=Path(folder);manifest_path=folder/'onnx/chunks.json'
    if manifest_path.exists():
        m=json.loads(manifest_path.read_text());blocks=[]
        for chunk in m['chunks']:
            if Path(chunk['file']).name!=chunk['file']:raise ValueError('Unsafe encoder chunk path')
            b=(manifest_path.parent/chunk['file']).read_bytes()
            if len(b)!=chunk['bytes'] or hashlib.sha256(b).hexdigest()!=chunk['sha256']:raise ValueError('Encoder chunk integrity failure')
            blocks.append(b)
        data=b''.join(blocks)
    else:data=(folder/'onnx/model_quantized.onnx').read_bytes()
    if hashlib.sha256(data).hexdigest()!=expected:raise ValueError('Encoder checksum mismatch')
    return data


def prepare_private_runtime(folder):
    # Isolate the optional runtime from installed native files that failed RECORD checks.
    import tempfile,zipfile,sys,importlib
    wheels=list((Path(folder).parent/'wheels').glob(f'onnxruntime-1.23.2-cp{sys.version_info.major}{sys.version_info.minor}-*.whl'))
    if not wheels:return
    destination=Path(tempfile.gettempdir())/'lawguard-onnxruntime-1.23.2'
    with zipfile.ZipFile(wheels[0]) as archive:
        for name in archive.namelist():
            if not (name.startswith('onnxruntime/') or name.startswith('onnxruntime-1.23.2.dist-info/')) or name.endswith('/'):
                continue
            relative=Path(name)
            if '..' in relative.parts:raise ValueError('Unsafe wheel path')
            data=archive.read(name);path=destination/relative
            if not path.exists() or hashlib.sha256(path.read_bytes()).digest()!=hashlib.sha256(data).digest():
                path.parent.mkdir(parents=True,exist_ok=True)
                temporary=path.with_name(path.name+'.tmp.'+str(__import__('os').getpid()));temporary.write_bytes(data);temporary.replace(path)
    sys.path.insert(0,str(destination));importlib.invalidate_caches()


def acquire_encoder(folder, config):
    folder=Path(folder);folder.mkdir(parents=True,exist_ok=True)
    files=['onnx/model_quantized.onnx','tokenizer.json','config.json','tokenizer_config.json','README.md']
    metadata={'repo':config['encoder_repo'],'revision':config['encoder_revision'],
      'base_model':'intfloat/multilingual-e5-small','base_revision':'614241f622f53c4eeff9890bdc4f31cfecc418b3',
      'base_license':'MIT per official base model card','export_license':'No additional exporter licence declared; base attribution retained','files':[]}
    for name in files:
        path=folder/name;path.parent.mkdir(parents=True,exist_ok=True)
        url=f"https://huggingface.co/{config['encoder_repo']}/resolve/{config['encoder_revision']}/{name}"
        if name.endswith('.onnx') and (folder/'onnx/chunks.json').exists():
            data=encoder_bytes(folder,config['encoder_sha256']);metadata['files'].append({'path':name,'url':url,'sha256':config['encoder_sha256'],'bytes':len(data),'storage':'verified small chunks; canonical full-file bytes reconstructed in RAM'});continue
        if not path.exists():
            with urllib.request.urlopen(url,timeout=45) as response,path.with_suffix(path.suffix+'.part').open('wb') as out:
                shutil.copyfileobj(response,out,1024*1024)
            path.with_suffix(path.suffix+'.part').replace(path)
        checksum=sha256(path)
        if name.endswith('.onnx') and checksum != config['encoder_sha256']:raise ValueError('Encoder checksum mismatch')
        if name=='tokenizer.json' and checksum!=config['tokenizer_sha256']:raise ValueError('Tokenizer checksum mismatch')
        metadata['files'].append({'path':name,'url':url,'sha256':checksum,'bytes':path.stat().st_size})
    (folder/'provenance.json').write_text(json.dumps(metadata,indent=2))
    return metadata


def verify_runtime_integrity():
    import importlib.metadata
    import base64
    distribution=importlib.metadata.distribution('onnxruntime')
    for file in distribution.files or []:
        if '.so' in Path(str(file)).name and file.hash and file.hash.mode=='sha256':
            actual=base64.urlsafe_b64encode(bytes.fromhex(sha256(distribution.locate_file(file)))).decode().rstrip('=')
            if actual!=file.hash.value:
                raise RuntimeError('ONNX Runtime native binary failed its installed RECORD checksum; repair the optional runtime before importing it')


class FrozenE5:
    def __init__(self, folder, config):
        model=encoder_bytes(folder,config['encoder_sha256'])
        prepare_private_runtime(folder)
        if sha256(Path(folder)/'tokenizer.json')!=config['tokenizer_sha256']:raise ValueError('Tokenizer checksum mismatch')
        verify_runtime_integrity()
        import onnxruntime as ort
        from tokenizers import Tokenizer
        ort.disable_telemetry_events()
        self.config=config
        self.tokenizer=Tokenizer.from_file(str(Path(folder)/'tokenizer.json'))
        self.tokenizer.no_truncation();self.tokenizer.no_padding()
        options=ort.SessionOptions();options.intra_op_num_threads=config['encoder_threads'];options.inter_op_num_threads=1
        options.log_severity_level=3
        self.session=ort.InferenceSession(model,sess_options=options,providers=['CPUExecutionProvider'])
        self.input_names={i.name for i in self.session.get_inputs()}
        self.pad_id=self.tokenizer.token_to_id('<pad>')

    def view(self, text):
        size=self.config['view_tokens']
        ids=None
        if len(text)>4096:
            window=1024
            while 2*window<len(text):
                head_end=next((i for i in range(window,len(text)) if text[i].isspace()),len(text))
                tail_start=next((i for i in range(len(text)-window,-1,-1) if text[i].isspace()),0)
                if head_end>=tail_start:break
                head=self.tokenizer.encode(text[:head_end],add_special_tokens=False).ids
                tail=self.tokenizer.encode(text[tail_start:],add_special_tokens=False).ids
                if len(head)>size//2+2 and len(tail)>size-size//2+2:
                    ids=head[:size//2]+tail[-(size-size//2):];break
                window*=2
        if ids is None:
            ids=self.tokenizer.encode(text,add_special_tokens=False).ids
            truncated=len(ids)>size
            if truncated:ids=ids[:size//2]+ids[-(size-size//2):]
        else:truncated=True
        return self.tokenizer.decode(ids,skip_special_tokens=True),truncated,len(ids)

    def encode(self, texts):
        import numpy as np
        encodings=[self.tokenizer.encode(self.config['prefix']+t) for t in texts]
        if any(len(e.ids)>self.config['max_length'] for e in encodings):
            raise ValueError('View exceeds fixed token budget; do not silently truncate a comparison input')
        width=max(len(e.ids) for e in encodings)
        ids=np.full((len(texts),width),self.pad_id,dtype=np.int64);mask=np.zeros_like(ids)
        for i,e in enumerate(encodings):ids[i,:len(e.ids)]=e.ids;mask[i,:len(e.ids)]=1
        inputs={'input_ids':ids,'attention_mask':mask}
        if 'token_type_ids' in self.input_names:inputs['token_type_ids']=np.zeros_like(ids)
        output=self.session.run(None,{k:v for k,v in inputs.items() if k in self.input_names})[0]
        pooled=(output*mask[:,:,None]).sum(axis=1)/mask.sum(axis=1)[:,None] if output.ndim==3 else output
        pooled=pooled.astype(np.float32)
        return pooled/np.maximum(np.linalg.norm(pooled,axis=1,keepdims=True),1e-12)

"""Synthetic masking/protocol fixtures, not citizen-domain legal validation."""
import numpy as np
import pytest
from ml.training.semantic_cpu import mask_sections
from scripts.train_semantic_cpu import metrics

@pytest.mark.parametrize('text',['Sections 302 and 34 IPC','u/s 420/406 I.P.C.','IPC 376AB','Section 106(2) BNS','302 read with 34 of the Indian Penal Code'])
def test_masks_explicit_reference_namespaces(text):
    result=mask_sections(text)
    assert 'LEGAL_REFERENCE' in result
    assert not any(char.isdigit() for char in result)


def test_mask_preserves_material_allegations_negation_dates_and_amounts():
    text='On 2024-06-30, he did not consent. Rs 5000 was missing. He was accused under Section 379 IPC.'
    result=mask_sections(text)
    assert '2024-06-30' in result and 'did not consent' in result and '5000' in result
    assert '379' not in result


def test_ranking_recall_is_record_normalized():
    truth=np.array([[1,0,1,0,0,0],[0,0,0,0,0,1]])
    scores=np.array([[.9,.8,.7,.6,.5,.4],[.9,.8,.7,.6,.5,.4]])
    result=metrics(truth,scores,np.full(6,.5),list('abcdef'))
    assert result['recall_at_5']==.5
    assert result['recall_at_10']==1


def test_small_chunk_encoder_cache_detects_corruption(tmp_path):
    import hashlib,json
    from ml.training.semantic_cpu import encoder_bytes
    folder=tmp_path/'onnx';folder.mkdir()
    raw=b'explicitly synthetic encoder-cache fixture'
    (folder/'part_000.bin').write_bytes(raw)
    digest=hashlib.sha256(raw).hexdigest()
    (folder/'chunks.json').write_text(json.dumps({'sha256':digest,'chunks':[{'file':'part_000.bin','bytes':len(raw),'sha256':digest}]}))
    assert encoder_bytes(tmp_path,digest)==raw
    (folder/'part_000.bin').write_bytes(b'corruption')
    with pytest.raises(ValueError,match='integrity'):encoder_bytes(tmp_path,digest)


def test_actual_frozen_encoder_smoke_if_local_assets_present():
    import json,importlib.util
    from pathlib import Path
    from ml.training.semantic_cpu import FrozenE5
    folder=Path('artifacts/v3_semantic_001/encoder')
    if not (folder/'onnx/chunks.json').exists() or not importlib.util.find_spec('onnxruntime'):
        pytest.skip('Optional local-only pretrained encoder not available in source-only CI')
    config=json.loads(Path('configs/semantic_v3.json').read_text())
    model=FrozenE5(folder,config)
    view,cut,_=model.view('This is a synthetic engineering fixture. '*100)
    assert cut
    for text in ['Synthetic engineering fixture without personal information. '*150,'यह केवल एक कृत्रिम परीक्षण कथन है। '*200,'ही केवळ कृत्रिम चाचणी आहे. '*200]:
        ids=model.tokenizer.encode(text,add_special_tokens=False).ids;n=config['view_tokens']
        expected=model.tokenizer.decode(ids[:n//2]+ids[-(n-n//2):],skip_special_tokens=True)
        assert model.view(text)[0]==expected
    outputs=model.encode([view,'query: synthetic fixture'])
    assert outputs.shape==(2,384) and np.isfinite(outputs).all()
    assert np.allclose(np.linalg.norm(outputs,axis=1),1,atol=1e-5)


@pytest.mark.parametrize('text_parts',[False,True])
def test_split_backup_roundtrip_and_tampering(tmp_path,text_parts):
    from scripts.semantic_backup import build_bundle,verify_or_restore
    root=tmp_path/'source';root.mkdir();file=root/'synthetic.txt';file.write_bytes(b'synthetic private fixture only'*1000)
    bundle=tmp_path/'bundle';build_bundle(root,[file],bundle,part_bytes=32,text_parts=text_parts)
    restored=tmp_path/'restored';report=verify_or_restore(bundle,restored)
    assert report['verified_parts']>1 and (restored/'synthetic.txt').read_bytes()==file.read_bytes()
    first=next(bundle.glob('backup.part*'));first.write_bytes(b'invalid')
    with pytest.raises(ValueError,match='integrity'):verify_or_restore(bundle)


def test_artifacts_only_restore_preserves_existing_source(tmp_path):
    from scripts.semantic_backup import build_bundle,verify_or_restore
    root=tmp_path/'source';(root/'artifacts').mkdir(parents=True)
    artifact=root/'artifacts/fixture.txt';artifact.write_text('synthetic artefact')
    source=root/'code.py';source.write_text('original synthetic source')
    folder=tmp_path/'backup';build_bundle(root,[artifact,source],folder,text_parts=True)
    target=tmp_path/'restore';target.mkdir();(target/'code.py').write_text('preserve existing source')
    verify_or_restore(folder,target,artifacts_only=True)
    assert (target/'code.py').read_text()=='preserve existing source'
    assert (target/'artifacts/fixture.txt').read_text()=='synthetic artefact'

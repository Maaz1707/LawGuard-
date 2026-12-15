#!/usr/bin/env python3
"""Bounded train/development-only CPU comparison; never promotes serving artefacts."""
import argparse
import gc
import gzip
import hashlib
import json
import os
from pathlib import Path
import resource
import platform
import sys
import time

os.environ.setdefault('OPENBLAS_NUM_THREADS','1');os.environ.setdefault('OMP_NUM_THREADS','1');os.environ.setdefault('TOKENIZERS_PARALLELISM','false')
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT))
import joblib
import numpy as np
import pandas as pd
import psutil
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.linear_model import LogisticRegression,SGDClassifier
from sklearn.multiclass import OneVsRestClassifier
from sklearn.model_selection import GroupShuffleSplit
from sklearn.preprocessing import MultiLabelBinarizer
from ml.calibration.thresholds import select_per_label_thresholds
from ml.evaluation.metrics import multilabel_metrics
from ml.training.semantic_cpu import FrozenE5,acquire_encoder,mask_sections,sha256,verify_runtime_integrity,prepare_private_runtime,encoder_bytes


def atomic_json(path,value):
    temp=Path(str(path)+'.tmp');temp.write_text(json.dumps(value,indent=2));temp.replace(path)


def metrics(y,scores,thresholds,classes):
    report=multilabel_metrics(y,scores,thresholds,classes)
    order=np.argsort(-scores,axis=1,kind='stable')
    for k in [5,10]:
        hits=np.take_along_axis(y,order[:,:k],axis=1).sum(axis=1)
        report[f'recall_at_{k}']=float(np.mean(hits/np.maximum(1,y.sum(axis=1))))
        report[f'micro_recall_at_{k}']=float(hits.sum()/max(1,y.sum()))
    return report


def load_data(config):
    manifest=pd.read_csv(ROOT/'datasets/processed/split_manifest.csv',dtype=str).fillna('')
    eligible=manifest[manifest.split.isin(['train','validation'])]
    ids=set(eligible.record_id);frames=[]
    # Shared source CSV is streamed, but only train/development IDs enter any retained data/features.
    for chunk in pd.read_csv(ROOT/'datasets/processed/lawguard_dataset.csv',usecols=['record_id','narrative','selected_ipc_labels'],dtype=str,chunksize=1000):
        chosen=chunk[chunk.record_id.isin(ids)]
        if len(chosen):frames.append(chosen)
    frame=pd.concat(frames,ignore_index=True).merge(eligible[['record_id','split','leakage_group']],on='record_id',validate='one_to_one').fillna('')
    assert frame.split.isin(['train','validation']).all() and len(frame)==len(ids)
    assert (frame.split=='train').sum()==config['training_records']
    assert (frame.split=='validation').sum()==config['development_records']
    assert not set(frame[frame.split=='train'].leakage_group)&set(frame[frame.split=='validation'].leakage_group)
    classes=json.loads((ROOT/'datasets/processed/dataset_statistics.json').read_text())['selection']['selected_labels']
    train=frame[frame.split=='train'];dev=frame[frame.split=='validation']
    binarizer=MultiLabelBinarizer(classes=classes).fit([classes])
    y_train=binarizer.transform(train.selected_ipc_labels.map(json.loads)).astype(np.int8)
    y_dev=binarizer.transform(dev.selected_ipc_labels.map(json.loads)).astype(np.int8)
    masked_train=[mask_sections(t) for t in train.narrative];masked_dev=[mask_sections(t) for t in dev.narrative]
    h=hashlib.sha256()
    for row,text in zip(pd.concat([train,dev]).itertuples(),masked_train+masked_dev):h.update(json.dumps([row.record_id,row.split,row.selected_ipc_labels,text],ensure_ascii=False).encode())
    tune,evaluate=next(GroupShuffleSplit(n_splits=1,test_size=.5,random_state=config['seed']).split(np.zeros(len(dev)),groups=dev.leakage_group))
    return train,dev,masked_train,masked_dev,y_train,y_dev,classes,tune,evaluate,h.hexdigest()


def vectorizer(config):
    return TfidfVectorizer(ngram_range=(1,2),min_df=2,max_features=config['tfidf_max_features'],sublinear_tf=True,strip_accents='unicode',dtype=np.float32)


def estimator(kind,config):
    if kind=='sgd':base=SGDClassifier(loss='log_loss',alpha=config['sgd_alpha'],class_weight='balanced',max_iter=config['sgd_max_iter'],tol=1e-3,random_state=config['seed'])
    else:base=LogisticRegression(C=config['embedding_lr_c'] if kind=='embedding' else config['tfidf_lr_c'],class_weight='balanced',solver='liblinear',max_iter=300,random_state=config['seed'])
    return OneVsRestClassifier(base,n_jobs=1)


def evaluate_scores(scores,y,classes,tune,holdout,config):
    thresholds=select_per_label_thresholds(y[tune],scores[tune],config['threshold_grid'])
    full_thresholds=select_per_label_thresholds(y,scores,config['threshold_grid'])
    return {'development_group_holdout':metrics(y[holdout],scores[holdout],thresholds,classes),
            'development_full_tuned':metrics(y,scores,full_thresholds,classes),
            'holdout_thresholds':thresholds.tolist(),'full_dev_thresholds':full_thresholds.tolist()}


def checkpoint(out,results,stage):
    results['last_completed_stage']=stage;results['peak_rss_bytes']=resource.getrusage(resource.RUSAGE_SELF).ru_maxrss*1024
    if results.get('protected_hashes'):
        assert all(sha256(ROOT/p)==h for p,h in results['protected_hashes'].items())
        results['protected_artefacts_unchanged']=True
    atomic_json(out/'results.json',results);atomic_json(ROOT/'reports/semantic_v3_results.json',results)
    with (ROOT/'LAWGUARD_V3_PROGRESS.md').open('a') as f:f.write(f"\nSemantic experiment checkpoint: `{stage}`; `artifacts/{out.name}/results.json`, aggregate `reports/semantic_v3_results.json`. Production not modified.\n")
    with (out/'execution.log').open('a') as log:log.write(stage+'\n')
    print(stage,flush=True)


def fit_comparison(name,kind,train_x,dev_x,y_train,y_dev,classes,tune,holdout,config,out,results,features=None):
    path=out/(name+'.joblib');score_path=out/(name+'_dev_scores.npy')
    if name in results.get('models',{}) and path.exists() and score_path.exists():return np.load(score_path)
    started=time.perf_counter();model=estimator(kind,config);model.fit(train_x,y_train);fit_seconds=time.perf_counter()-started
    scores=model.predict_proba(dev_x).astype(np.float32);report=evaluate_scores(scores,y_dev,classes,tune,holdout,config)
    report.update({'fit_seconds':fit_seconds,'peak_rss_bytes':resource.getrusage(resource.RUSAGE_SELF).ru_maxrss*1024,'training_records':len(y_train),'development_records':len(y_dev),'input_view':'full section-masked narratives' if name=='masked_sgd_full' else 'identical section-masked 240-token head/tail view','artifact':str(path.relative_to(ROOT))})
    joblib.dump({'classifier':model,'vectorizer':features,'classes':classes,'thresholds':report['holdout_thresholds'],'configuration':config,'input_view':report['input_view'],'target':'IPC','experimental_not_serving':True},path,compress=3)
    np.save(score_path,scores);report['artifact_sha256']=sha256(path);report['model_size_bytes']=path.stat().st_size;results.setdefault('models',{})[name]=report
    checkpoint(out,results,name);return scores


def batches(encoder,texts,config):
    return np.vstack([encoder.encode(texts[i:i+config['batch_size']]) for i in range(0,len(texts),config['batch_size'])])


def main():
    parser=argparse.ArgumentParser(description=__doc__);parser.add_argument('--stage',choices=['sparse','all','encoder'],default='all');args=parser.parse_args()
    config=json.loads((ROOT/'configs/semantic_v3.json').read_text());out=ROOT/'artifacts'/config['run_id'];out.mkdir(parents=True,exist_ok=True)
    if args.stage=='encoder':
        acquire_encoder(ROOT/'artifacts'/config.get('encoder_cache_run',config['run_id'])/'encoder',config)
        print('Pinned public encoder cache verified; no datasets or classifiers processed');return
    protected={str(p):sha256(ROOT/p) for p in ['artifacts/tfidf_logreg/model.joblib','artifacts/tfidf_logreg_calibrated/calibration.joblib','datasets/processed/split_manifest.csv']}
    started=time.perf_counter();data=load_data(config);train,dev,texts,dtexts,y,dy,classes,tune,holdout,fingerprint=data
    results=json.loads((out/'results.json').read_text()) if (out/'results.json').exists() else {'configuration':config,'models':{},'historical_0_5430_is_not_exactly_reproduced':True}
    if any(config.get(k)!=v for k,v in results.get('configuration',{}).items()):raise ValueError('Configuration changed; use a new run_id rather than overwrite prior experiments')
    results['configuration']=config
    if results.get('input_sha256',fingerprint)!=fingerprint:raise ValueError('Input cache fingerprint changed')
    if args.stage=='all' and results.get('last_completed_stage') in {'embedding_stopped_resource_gate','embedding_stopped_performance_gate','complete'}:
        assert all(sha256(ROOT/p)==h for p,h in results['protected_hashes'].items())
        print('Reused completed experimental checkpoint; no model refitting',flush=True);return
    results['resource_environment']={'cpu_cores':len(os.sched_getaffinity(0)),'ram_total_bytes':psutil.virtual_memory().total,'available_ram_at_entry_bytes':psutil.virtual_memory().available,'free_disk_at_entry_bytes':psutil.disk_usage(out).free,'gpu_devices':list(map(str,Path('/dev').glob('nvidia[0-9]*'))),'external_compute_used':False}
    results.update({'masking_changed_records':{'train':sum(a!=b for a,b in zip(train.narrative,texts)),'development':sum(a!=b for a,b in zip(dev.narrative,dtexts))},'input_sha256':fingerprint,'counts':{'train':len(y),'development':len(dy),'threshold_tune':len(tune),'development_holdout':len(holdout),'test_used':0},'protected_hashes':protected,
      'evaluation_caveat':'Full-development tuned metrics are optimistically threshold-fitted on their scoring records. Group holdout uses separate tuning records, but development data had prior historical exposure.',
      'ranking_metric':'Recall@k is mean per-record fraction of historical IPC labels recovered, not legal applicability',
      'masking_limit':'Explicit section-reference spans masked; court outcome words are retained. Historical exact masker/hyperparameters unavailable.'})
    import sklearn
    results['software']={'python':platform.python_version(),'numpy':np.__version__,'scikit_learn':sklearn.__version__}
    np.savez(out/'development_roles.npz',tune=tune,holdout=holdout)
    atomic_json(out/'record_order.json',{'train':train.record_id.tolist(),'development':dev.record_id.tolist()})
    if not results['models'] and config.get('baseline_run'):
        reference=json.loads((ROOT/'artifacts'/config['baseline_run']/'results.json').read_text())
        assert reference['input_sha256']==fingerprint
        for key in ['seed','mask_protocol','sgd_alpha','sgd_max_iter','tfidf_max_features','threshold_grid']:
            assert reference['configuration'][key]==config[key]
        results['models']['masked_sgd_full']=reference['models']['masked_sgd_full']
        results['reused_full_text_baseline']=config['baseline_run']
    encoder_folder=ROOT/'artifacts'/config.get('encoder_cache_run',config['run_id'])/'encoder'
    if 'masked_sgd_full' not in results['models']:
        t=time.perf_counter();v=vectorizer(config);tx=v.fit_transform(texts);dx=v.transform(dtexts);results['full_tfidf_feature_seconds']=time.perf_counter()-t
        fit_comparison('masked_sgd_full','sgd',tx,dx,y,dy,classes,tune,holdout,config,out,results,v);del tx,dx,v;gc.collect()
    if args.stage=='sparse':return
    print("masked_data_loaded",flush=True)
    prepare_private_runtime(encoder_folder)
    verify_runtime_integrity()
    import onnxruntime,tokenizers
    results['software'].update(onnxruntime=onnxruntime.__version__,tokenizers=tokenizers.__version__)
    acquire_encoder(encoder_folder,config)
    t=time.perf_counter();encoder=FrozenE5(encoder_folder,config);load_seconds=time.perf_counter()-t
    print('encoder_loaded',flush=True)
    t=time.perf_counter();views=[];dviews=[];truncated=0
    if results.get('pilot',{}).get('performance_gate_passed') is True:
        print('Reused completed pilot',flush=True)
    else:
        timing_views=[encoder.view(text)[0] for text in texts[:config['timing_records']]]
        encoder.encode(timing_views[:2]);n=config['timing_records'];t=time.perf_counter();batches(encoder,timing_views,config);seconds=time.perf_counter()-t
        projected=seconds/n*(len(texts)+len(dtexts));rss=psutil.Process().memory_info().rss
        smoke=batches(encoder,['एक व्यक्ति ने मुझे धमकी दी।','एका व्यक्तीने मला धमकी दिली.','mereko maara','A synthetic person reported a threat.'],config)
        pilot={'model_load_seconds':load_seconds,'timing_records':n,'encoding_seconds':seconds,'projected_full_encoding_seconds':projected,'rss_bytes':rss,'multilingual_engineering_smoke_finite':bool(np.isfinite(smoke).all()),'multilingual_accuracy':None}
        pilot['encoder_sha256_after_inference']=hashlib.sha256(encoder_bytes(encoder_folder,config['encoder_sha256'])).hexdigest()
        assert pilot['encoder_sha256_after_inference']==config['encoder_sha256'],'Encoder source changed during execution'
        pilot['resource_gate_passed']=bool(projected<=config['max_projected_encoding_seconds'] and rss<=config['max_rss_bytes'] and psutil.disk_usage(out).free>300*1024**2)
        results['pilot']=pilot;checkpoint(out,results,'embedding_resource_pilot')
        if not pilot['resource_gate_passed']:
            results['decision']='Resource gate failed; retain production and masked sparse experimental reference';checkpoint(out,results,'embedding_stopped_resource_gate');return
        rng=np.random.default_rng(config['seed']);ti=np.sort(rng.choice(len(y),min(config['pilot_train'],len(y)),replace=False));di=np.sort(rng.choice(len(dy),min(config['pilot_development'],len(dy)),replace=False))
        # Pilot thresholds use the tuning role only; evaluation uses disjoint development groups.
        pt=np.flatnonzero(np.isin(di,tune));ph=np.flatnonzero(np.isin(di,holdout));assert len(pt) and len(ph)
        pilot_train_views=[encoder.view(texts[i])[0] for i in ti];pilot_dev_views=[encoder.view(dtexts[i])[0] for i in di]
        a=batches(encoder,pilot_train_views,config);b=batches(encoder,pilot_dev_views,config)
        em=estimator('embedding',config).fit(a,y[ti]);es=em.predict_proba(b);ev=vectorizer(config);sx=ev.fit_transform(pilot_train_views);sd=ev.transform(pilot_dev_views);sm=estimator('sgd',config).fit(sx,y[ti]);ss=sm.predict_proba(sd)
        lm=estimator('lr',config).fit(sx,y[ti]);ls=lm.predict_proba(sd)
        pe=evaluate_scores(es,dy[di],classes,pt,ph,config);ps=evaluate_scores(ss,dy[di],classes,pt,ph,config);pl=evaluate_scores(ls,dy[di],classes,pt,ph,config)
        pilot.update({'training_records':len(ti),'development_records':len(di),'threshold_tune_records':len(pt),'development_holdout_records':len(ph),'view_tokens':config['view_tokens'],'embedding_lr':pe,'matched_view_sgd':ps,'matched_view_tfidf_lr':pl})
        e,s=pe['development_group_holdout'],ps['development_group_holdout']
        pilot['performance_gate_passed']=bool(e['micro_f1']>=s['micro_f1']-config['pilot_micro_f1_tolerance'] or e['recall_at_10']>=s['recall_at_10']+config['pilot_recall10_gain'])
        joblib.dump({'embedding_classifier':em,'sgd':sm,'tfidf_lr':lm,'vectorizer':ev,'train_indices':ti,'dev_indices':di,'classes':classes,'configuration':config,'thresholds':{'embedding':pe['holdout_thresholds'],'sgd':ps['holdout_thresholds'],'tfidf_lr':pl['holdout_thresholds']},'experimental_not_serving':True},out/'pilot_models.joblib',compress=3)
        np.savez(out/'pilot_predictions.npz',embedding=es,sgd=ss,tfidf_lr=ls,dev_indices=di);checkpoint(out,results,'embedding_performance_pilot')
        del em,sm,lm,sx,sd,a,b;gc.collect()
        if not pilot['performance_gate_passed']:
            results['decision']='E5 pilot failed predefined relative-performance gate; no full embedding cache or serving change';checkpoint(out,results,'embedding_stopped_performance_gate');return
    t=time.perf_counter()
    for original,destination in [(texts,views),(dtexts,dviews)]:
        for text in original:
            view,cut,_=encoder.view(text);destination.append(view);truncated+=int(cut)
    viewhash=hashlib.sha256('\n'.join(views+dviews).encode()).hexdigest();results['view_sha256']=viewhash
    results['bounded_view']={'tokens':config['view_tokens'],'truncated_records':truncated,'total_records':len(views)+len(dviews),'preparation_seconds':time.perf_counter()-t}
    print('bounded_views_prepared',len(views)+len(dviews),flush=True)
    allviews=views+dviews;cache=out/'embedding_shards';cache.mkdir(exist_ok=True);state_path=out/'embedding_state.json'
    state={'view_sha256':viewhash,'encoder_sha256':config['encoder_sha256'],'completed':0,'chunks':[],'format':'npy-shards-v1'}
    if state_path.exists():
        old=json.loads(state_path.read_text());assert old['view_sha256']==viewhash and old['encoder_sha256']==state['encoder_sha256'] and old.get('format')=='npy-shards-v1';state=old
        for chunk in state['chunks']:assert sha256(cache/chunk['file'])==chunk['sha256']
    t=time.perf_counter()
    for i in range(state['completed'],len(allviews),1024):
        end=min(i+1024,len(allviews));block=batches(encoder,allviews[i:end],config);path=cache/f'part_{i:06}.npy'
        with path.with_suffix('.tmp').open('wb') as f:np.save(f,block)
        path.with_suffix('.tmp').replace(path)
        state['chunks'].append({'file':path.name,'sha256':sha256(path),'start':i,'end':end});state['completed']=end;atomic_json(state_path,state)
        print('embedding_cache',end,'/',len(allviews),flush=True)
    matrix=np.vstack([np.load(cache/chunk['file']) for chunk in state['chunks']]);assert matrix.shape==(len(allviews),384)
    assert hashlib.sha256(encoder_bytes(encoder_folder,config['encoder_sha256'])).hexdigest()==config['encoder_sha256']
    results['embedding_cache']={'path':str(cache.relative_to(ROOT)),'sha256':hashlib.sha256(matrix.tobytes()).hexdigest(),'bytes':sum(p.stat().st_size for p in cache.glob('*.npy')),'encoding_seconds_this_execution':time.perf_counter()-t,'records':len(allviews),'dimensions':384,'format':'checksummed 1024-row npy shards'}
    with gzip.open(out/'masked_bounded_views.jsonl.gz','wt',compresslevel=1) as f:
        for record_id,text in zip(train.record_id.tolist()+dev.record_id.tolist(),allviews):f.write(json.dumps({'record_id':record_id,'text':text},ensure_ascii=False)+'\n')
    checkpoint(out,results,'frozen_embedding_cache_complete')
    del encoder;gc.collect()
    fit_comparison('e5_frozen_lr','embedding',matrix[:len(y)],matrix[len(y):],y,dy,classes,tune,holdout,config,out,results)
    t=time.perf_counter();v=vectorizer(config);tx=v.fit_transform(views);dx=v.transform(dviews);results['matched_view_feature_seconds']=time.perf_counter()-t
    fit_comparison('matched_view_sgd','sgd',tx,dx,y,dy,classes,tune,holdout,config,out,results,v)
    fit_comparison('matched_view_tfidf_lr','lr',tx,dx,y,dy,classes,tune,holdout,config,out,results,v)
    names=['e5_frozen_lr','matched_view_sgd','matched_view_tfidf_lr'];best=max(names,key=lambda name:results['models'][name]['development_group_holdout']['micro_f1'])
    results['best_comparable_experimental_model']=best;results['decision']='Production unchanged. Experimental selection uses grouped development holdout only; calibration and independent citizen validation required before any future promotion.'
    results['execution_seconds']=time.perf_counter()-started
    assert all(sha256(ROOT/p)==h for p,h in protected.items())
    results['protected_artefacts_unchanged']=True;checkpoint(out,results,'complete')

if __name__=='__main__':main()

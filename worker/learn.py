"""Serial synthetic demonstrations, supervised cloning and on-policy REINFORCE."""
import gzip
import json
import math
import platform
import random
import resource
import statistics
import sys
import time
from pathlib import Path

from lane import Runner, digest, guard, check
from tasks import bindings, load, episode

sdk,out=[Path(a).resolve() for a in sys.argv[1:]]
guard(out.parent)
out.mkdir()
start=time.monotonic()
tasks=load(bindings())
runner=Runner(sdk/'judas_physics_runner')
summary=dict(sdk=digest(sdk/'SDK_MANIFEST.json'),runner=digest(sdk/'judas_physics_runner'),
             sources={p:digest(Path(p)) for p in ['worker/tasks.py','worker/learn.py',
                      'worker/lane.py','tasks/axis.json','tasks/PROTOCOL.md']},
             python=sys.version,os=platform.platform(),evaluations=[],costs={})
raw=gzip.open(out/'episodes.jsonl.gz','wt',compresslevel=2)


def record(label,name,data):
    raw.write(json.dumps([label,name,data],allow_nan=False,separators=(',',':'))+'\n')
    summary['costs'][label]=summary['costs'].get(label,0)+len(data['rows'])


def imported(path,name):
    check(path.stat().st_size<1024**2,'import limit')
    data=json.loads(path.read_text())
    check(data['provider']=='studio-synthetic-v1' and data['task']==tasks[name]
          and len(data['episodes'])==12,'provenance')
    for seed,item in enumerate(data['episodes']):
        check(item==episode(runner,tasks[name],seed),'misaligned demo')
    return [r for e in data['episodes'] for r in e['rows']]


def clone(name):
    demos=[episode(runner,tasks[name],s) for s in range(12)]
    path=out/(name+'.json')
    path.write_text(json.dumps(dict(provider='studio-synthetic-v1',task=tasks[name],episodes=demos)))
    for d in demos:
        record('demonstration',name,d)
    samples=imported(path,name)
    bad=json.loads(path.read_text())
    bad['episodes'][0]['rows'][0]['after'][0]+=1
    invalid=out/(name+'-bad.json')
    invalid.write_text(json.dumps(bad))
    try:
        imported(invalid,name)
    except RuntimeError as exc:
        check(str(exc)=='misaligned demo','unexpected rejection')
    else:
        raise AssertionError('accepted shifted trajectory')
    w=[0.,0.]
    for _ in range(60):
        for row in samples:
            x,y=row['features']
            pred=math.tanh(w[0]*x+w[1]*y)
            grad=.015*(row['action']-pred)*(1-pred**2)
            w=[w[0]+grad*x,w[1]+grad*y]
    return w


def evaluate(label,name,w,seeds):
    guard(out.parent)
    results=[]
    for seed in seeds:
        trial=episode(runner,tasks[name],seed,w)
        record(label,name,trial)
        results.append(trial)
    row=dict(label=label,task=name,weights=w,n=len(results),
             violations=sum(e['reason']=='boundary' for e in results),
             error=statistics.mean(e['error'] for e in results),
             score=statistics.mean(e['score'] for e in results))
    summary['evaluations'].append(row)


def train(name,init,stream,method):
    rng=random.Random(stream)
    w=list(init)
    for batch in range(12):
        episodes=[]
        for j in range(4):
            trial=episode(runner,tasks[name],100+batch*4+j,w,rng)
            record(f'{method}/{stream}/train',name,trial)
            returns=[]
            g=0.
            for r in reversed(trial['rows']):
                g=r['reward']+.96*g
                returns.append(g)
            episodes.append((trial['rows'],returns[::-1]))
        grad=[0.,0.]
        # Leave-one-episode-out baseline at the same decision index.
        for j,(rows,returns) in enumerate(episodes):
            for i,row in enumerate(rows):
                baseline=sum(gs[i] if i<len(gs) else 0 for k,(_,gs) in enumerate(episodes) if k!=j)/3
                scale=(returns[i]-baseline)*row['noise']/.04*(1-row['mean']**2)
                for k in range(2):
                    grad[k]+=scale*row['features'][k]/240
        norm=max(1,math.hypot(*grad))
        w=[v+.12*g/norm for v,g in zip(w,grad)]
        check(all(math.isfinite(x) and abs(x)<16 for x in w),'invalid weights')
        if (batch+1)%4==0:
            evaluate(f'{method}/{stream}/validation/{4*(batch+1)}',name,w,range(10000,10004))
    return w


try:
    frozen={}
    for name in ('lane','reverse'):
        record('failed-control',name,episode(runner,tasks[name],0,[0,0]))
        cloned=clone(name)
        methods={'authored':None,'clone':cloned}
        for stream in (42,43,44):
            for method,init in [('scratch',[0.,0.]),('fine',cloned)]:
                methods[f'{method}/{stream}']=train(name,init,stream,method)
        frozen[name]=methods
    (out/'locked.json').write_text(json.dumps(frozen,indent=2,allow_nan=False))
    for name in ('lane','wide','reverse'):
        for method,w in frozen['lane' if name=='wide' else name].items():
            evaluate('test/'+method,name,w,range(20000,20100))
        print('tested',name,flush=True)
finally:
    raw.close()
    runner.close()
summary.update(seconds=time.monotonic()-start,raw=digest(out/'episodes.jsonl.gz'),
               peak_kib=[resource.getrusage(who).ru_maxrss for who in
                         [resource.RUSAGE_SELF,resource.RUSAGE_CHILDREN]])
(out/'report.json').write_text(json.dumps(summary,indent=2,allow_nan=False))
print(summary['seconds'],summary['peak_kib'])

"""Fit one weak-side decision from pre-tuck joint error and check frozen trials."""
import json
import random
import sys
from pathlib import Path
from recovery import Trial, ROOT, ZERO, patch
from recovery_checks import read_model


def fit_gate(path):
    rows={r['label']:r for r in map(json.loads,path.read_text().splitlines())}
    errors=[]
    for i in range(14):
        a,b=[rows[f'weak-{i}-{j}'] for j in range(2)]
        assert a['scene']==b['scene'] and a['sense'][0][:-1]==b['sense'][0][:-1]
        errors.append((a['sense'][0][7],a['success'],b['success']))
    # Keep hip adjustment when both options failed. Split only recoverable pairs.
    lo=max(e for e,a,b in errors if a)
    hi=min(e for e,a,b in errors if not a and b)
    if lo>=hi:
        raise ValueError('overlap, no safe one-dimensional separation')
    return (lo+hi)/2


def guarded(code,threshold):
    return patch(code,'this.choice=weights[context];',f"""{{
     const weakSide=this.regions[1].effortWeight===.5 && context===1;
     this.choice=weakSide && err<{threshold} ? 0 : weights[context];
    }}""")


if __name__=='__main__':
    engine,sdk=map(lambda x:Path(x).resolve(),sys.argv[1:3])
    t=Trial(engine,sdk,ROOT/'out/p6-error')
    policy=read_model(ROOT/'evidence/p6/policy.json',t.lab/'lab.js')
    threshold=fit_gate(ROOT/'out/p6-knee2/episodes.jsonl')
    print('threshold',threshold)
    for i in range(22):
        m,dy=(2.46 if i==0 else 2.78),0
        if i>=2:
            rng=random.Random(90000+i)
            m=rng.uniform(2.22,2.98)
            dy=rng.uniform(.0001,.012)
        for j in range(3):
            t.run(f'gate-{i}-{j}',m,ZERO if j==0 else policy,'A',.5,dy,
                  transform=(lambda code:guarded(code,threshold)) if j==2 else None)

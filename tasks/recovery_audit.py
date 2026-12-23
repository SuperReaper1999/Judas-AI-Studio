"""Paired P6d gates on recorded and optionally raw player outputs."""
import gzip
import json
import sys
from statistics import mean
from recovery import ROOT, assess
from recovery_falls import evaluate

folder=ROOT/'evidence/p6d'
def rows(name):
    return [json.loads(l) for l in (folder/(name+'.jsonl')).read_text().splitlines()]

def compare():
    cases={}
    nominal=rows("nominal")
    assert len(nominal)==len({r["scene"] for r in nominal})==100
    assert sum(r["success"] for r in nominal)>=95
    assert max(r["maxStep"] for r in nominal)<.06
    print("nominal",sum(r["success"] for r in nominal),max(r["maxStep"] for r in nominal))
    for name in ('closed','admit','shoulder'):
        for row in rows(name):
            kind,mass,bone=row['name'].split('-')
            if kind=='active' and name!='shoulder':continue
            cases.setdefault((float(mass),int(bone)),{})[kind]=row
    for row in map(json.loads,(ROOT/'evidence/p6c/masses.jsonl').read_text().splitlines()):
        cases[row['mass'],row['bone']].update(zip(('stock','reach'),row['pair']))
    assert cases.pop((1.35,7))['active']['outcome']=='walk'
    assert len(cases)==46
    for key,group in cases.items():
        assert len(group)==3 and len({r['fallDigest'] for r in group.values()})==1
        for r in group.values():
            assert r['outcome'] in ('passive','walk') and r.get('maxStep',0)<.06
        if any(group[v]['outcome']=='walk' for v in ('stock','reach')):
            assert group['active']['outcome']=='walk',key
    for label,masses in [('initial',[1.7,2.1,2.5,2.9]),('calibration',[i/10 for i in range(15,32)]),
                         ('fresh',[1.55,1.85,2.15,2.45,2.75,3.05])]:
        groups=[cases[m,b] for m in masses for b in (7,13)]
        print(label,len(groups),{v:sum(g[v]['outcome']=='walk' for g in groups) for v in ('stock','reach','active')})
    legs=rows('legs')
    assert len(legs)==24
    for r in legs:
        if r['label'].startswith('0.08-'):
            assert r['release']==[75] and not r['firstMotor']
        else:
            assert r['success']
    cost=[mean(r['torque2'] for r in legs if r['success'] and r['label'].endswith(str(i))) for i in (0,1)]
    assert cost[1]<cost[0]
    assert all(r['outside001Rad']==0 for r in rows('angles'))
    print('leg torque integral',cost)
    if '--raw' in sys.argv:
        for r in legs:
            log=gzip.decompress((ROOT/'out/p6-leg2'/(r['label']+'.gz')).read_bytes()).decode()
            assert assess(log)['trajectory']==r['trajectory']
        for r in rows('shoulder'):
            sample=evaluate(ROOT/'out/p6-shoulder'/r['name']/'log')
            assert all(r[k]==v for k,v in sample.items())


if __name__=='__main__':
    compare()

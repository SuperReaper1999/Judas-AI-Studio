"""Vary only passive-to-active gathering duration on the stock forward fall."""
import json
import math
import subprocess
import sys
from pathlib import Path
from recovery import Trial, ROOT, patch, script, digest
from recovery_checks import play, read_model


def evaluate(path):
    lines=path.read_text().splitlines()
    def samples(name):
        return [json.loads(s.split(' ',2)[2]) for s in lines if s.startswith('JS: '+name+' ')]
    fall,pivot,rise,motor=map(samples,['fall','pivot','rise','motor'])
    assert samples('hit')==[20] and fall[0][2]>.9 and fall[-1][2]<.35
    assert all(f[5]>4 and f[6]<.12 and f[7]<.45 for f in fall[-18:])
    result=dict(settled=fall[-1][0],facing=fall[-1][4],fallDigest=digest_rows(fall),trim=samples('trim'))
    if pivot:
        points=[fall[-1][1:4]]+[p[1:] for p in pivot]
        steps=[math.dist(p,q) for p,q in zip(points,points[1:])]
        result.update(first=steps[0],maxStep=max(steps))
        assert steps[0]<.015 and max(steps)<.06
    if motor:
        walk=motor[22][3]-motor[-1][3]
        assert walk>.9 and all(m[4] for m in motor[2:])
        assert all(min(p[7:9])>0 and p[4]>.985 for p in rise[-24:])
        assert not samples('release') and not samples('unsafe')
        result.update(outcome='walk',walk=walk,motor=motor[0][0])
    else:
        state,=samples('afterRelease') or samples('retired')
        assert state['mode']=='passive' and all(d['torque']==0 for d in state['drives'])
        assert max(p[2] for p in pivot[-60:] or fall[-18:])<.35
        result.update(outcome='passive',release=samples('release') or samples('unsafe'))
    return result


def digest_rows(data):
    import hashlib
    return hashlib.sha256(json.dumps(data).encode()).hexdigest()


def trial(t,game,base,policy,kick,n):
    code=patch(base,'35 : -60','35 : -'+str(kick))
    for key,value in [('this.gather<60','this.gather<'+str(n)),
                      ('this.gather===60','this.gather==='+str(n)),('/3600','/'+str(n*n))]:
        code=patch(code,key,value)
    code=script(code,policy)
    if n!=60:
        code=patch(code,'k===76 && !this.live','k===76 && (!this.live || this.chosen==="Rise")')
        code=patch(code,'reduction>0 && !this.supine && !this.live','reduction>0 && !this.supine')
    js=game/'Assets/scripts/lab.js'
    js.write_text(code)
    name=f'fall-{kick}-{n}'
    play(t,game,t.out,name,'ACTION strike 1 20 23\n',840)
    r=evaluate(t.out/name/'log')
    r.update(kick=kick,ticks=n,script=digest(js))
    print(name,r['outcome'],r['trim'],r.get('release'),flush=True)
    with (t.out/'results.jsonl').open('a') as f:
        f.write(json.dumps(r)+'\n')
    return r


if __name__=='__main__':
    engine,sdk=[Path(x).resolve() for x in sys.argv[1:3]]
    t=Trial(engine,sdk,ROOT/'out/p6-falls')
    game=t.out/'game'
    subprocess.run([sys.executable,'-B',t.lab/'generate.py',game,'fall'],env=t.env,check=True)
    with (t.out/'cook.json').open('w') as log:
        subprocess.run([sdk/'judas_model_import_cli','--recipe',game/'Imports/performer.judasimport'],
                       stdout=log,check=True,env=t.env,timeout=90)
    base=(game/'Assets/scripts/lab.js').read_text()
    policy=read_model(ROOT/'evidence/p6/policy.json',t.lab/'lab.js')
    runs=[trial(t,game,base,policy,60,n) for n in (60,45,75,90,120)]
    assert len({r['fallDigest'] for r in runs})==1
    wins=[r['ticks'] for r in runs if r['outcome']=='walk']
    if wins and 60 not in wins:
        best=min(wins)
        for kick in (58,62):
            a,b=[trial(t,game,base,policy,kick,n) for n in (60,best)]
            assert a['fallDigest']==b['fallDigest']

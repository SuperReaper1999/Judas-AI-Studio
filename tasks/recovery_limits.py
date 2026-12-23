"""Rejected mass threshold and independent hinge coordinate probe."""
import gzip
import json
import math
import random
import sys
from pathlib import Path
from recovery import Trial, ROOT, ZERO, patch
from recovery_checks import read_model


def guard_arm(source):
    original='this.choice=weights[context];'
    return patch(source,original,"""{
     const impairedA=this.regions[1].effortWeight<1;
     this.choice=impairedA && context===1 && massA<2*massB ? 0 : weights[context];
    }""")


def instrument(source):
    return patch(source,"  const floor=world.entity('1');","""  const knee=r.body('ShinA'), thigh=r.body('ThighA');
  console.log('hinge '+JSON.stringify([k,knee.transform.rotation,thigh.transform.rotation,
                  knee.angularVelocity,thigh.angularVelocity]));
  const floor=world.entity('1');""")


def measure(file,lower,upper):
    # Identity joint frames. Rotate parent Y into child space, project on Y,Z.
    angles=[]
    speeds=[]
    for line in gzip.open(file,'rt'):
        if not line.startswith('JS: hinge '):continue
        k,c,p,u,v=json.loads(line[10:])
        def axis(q,z):
            x,y,b,w=[q[j] for j in 'xyzw']
            if z:return (2*(x*b+w*y),2*(y*b-w*x),1-2*(x*x+y*y))
            return (2*(x*y-w*b),1-2*(x*x+b*b),2*(y*b+w*x))
        def dot(a,b):return sum(i*j for i,j in zip(a,b))
        ref=axis(p,False)
        angles.append(math.atan2(dot(axis(c,True),ref),dot(axis(c,False),ref)))
        speeds.append(math.dist([u[j] for j in 'xyz'],[v[j] for j in 'xyz']))
    assert len(angles)>200 and all(map(math.isfinite,angles+speeds))
    result=dict(samples=len(angles),minRad=min(angles),maxRad=max(angles),peakRelativeRadSec=max(speeds))
    if lower is not None:
        gaps=[min(a-lower,upper-a) for a in angles]
        result.update(bounds=[lower,upper],withinOrPast001Rad=sum(g<=.01 for g in gaps),
                      outside001Rad=sum(g<-.01 for g in gaps),maxBeyondRad=max(0,-min(gaps)))
    return result


def run(t,policy):
    stock=t.base
    t.original=instrument(t.original)
    for name,lower in [('free',None),('wide',-2.9),('restricted',-2.9)]:
        t.base=stock
        upper=1.8 if name=='restricted' else 2.9
        if lower is not None:
            for field,old,new in [('constraint','2','1'),('limits','false','true'),('upper','2.9',str(upper))]:
                key='ragdoll.bone.6.'+field+' '
                t.base=patch(t.base,key+old+'\n',key+new+'\n')
        for i,action in enumerate([ZERO,policy]):
            label=f'{name}-{i}'
            t.run(label,2.7,action)
            result=measure(t.out/(label+'.gz'),lower,upper)
            print(label,result,flush=True)
            with (t.out/'angles.jsonl').open('a') as f:
                f.write(json.dumps(dict(label=label,**result))+'\n')


if __name__=='__main__':
    engine,sdk=map(lambda x:Path(x).resolve(),sys.argv[1:3])
    t=Trial(engine,sdk,ROOT/'out/p6-knee2')
    policy=read_model(ROOT/'evidence/p6/policy.json',t.lab/'lab.js')
    stock_scene,stock_script=t.base,t.original
    run(t,policy)
    t.base,t.original=stock_scene,stock_script
    for i in range(14):
        m,dy=(2.46 if i==0 else 2.78),0
        if i>=2:
            rng=random.Random(70000+i)
            m=rng.uniform(2.15,2.69) if i%2==0 else rng.uniform(2.71,3.09)
            dy=rng.uniform(.0001,.012)
        for j in range(3):
            t.run(f'weak-{i}-{j}',m,ZERO if j==0 else policy,'A',.5,dy,transform=guard_arm if j==2 else None)

"""Fail closed on a knee whose range cannot cover the lab's authored tuck."""
from recovery_limits import instrument, measure
import gzip
import json
import sys
from pathlib import Path
from recovery import Trial, ROOT, patch
from recovery_checks import read_model


def protect(scene, source):
    fields=dict(line.strip().split(' ',1) for line in scene.splitlines()
                if line.strip().startswith('ragdoll.bone.'))
    for i in (6,12):
        prefix=f'ragdoll.bone.{i}.'
        if fields[prefix+'constraint']=='1' and fields[prefix+'limits']=='true':
            if any(fields[prefix+k]!='1 0 0 0' for k in ('frame-a','frame-b')):
                raise ValueError('only identity knee frames measured')
            if not (float(fields[prefix+'lower'])<=-.01 and float(fields[prefix+'upper'])>=2.55):
                return patch(source,'if(this.blocked ||','if(k>=75 || this.blocked ||')
    return source


if __name__=='__main__':
    engine,sdk=[Path(x).resolve() for x in sys.argv[1:3]]
    t=Trial(engine,sdk,ROOT/'out/p6-clearance')
    policy=read_model(ROOT/'evidence/p6/policy.json',t.lab/'lab.js')
    source=instrument(t.original)
    base=t.base
    for i,upper in [(6,1.8),(12,2.15),(6,2.9)]:
        t.base=base
        for field,old,new in [('constraint','2','1'),('limits','false','true'),('upper','2.9',str(upper))]:
            key=f'ragdoll.bone.{i}.'+field+' '
            t.base=patch(t.base,key+old+'\n',key+new+'\n')
        t.original=protect(t.base,source)
        label=f'knee-{i}-{upper}'
        row=t.run(label,2.7,policy)
        if upper<2.55:
            assert row['release']==[75] and not row['firstMotor'] and not row['trim']
            state,=[json.loads(line.split(' ',2)[2]) for line in gzip.open(t.out/(label+'.gz'),'rt')
                    if line.startswith('JS: afterRelease ')]
            assert state['mode']=='passive' and state['drives'] and all(d['torque']==0 for d in state['drives'])
        else:
            assert row['success']
        if i==6:
            result=measure(t.out/(label+'.gz'),-2.9,upper)
            print(result)
            assert result['outside001Rad']==0

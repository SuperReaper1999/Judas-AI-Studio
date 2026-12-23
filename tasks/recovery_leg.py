"""Unseen combinations of leg effort, sole mass and knee range."""
import json
import sys
from pathlib import Path
from recovery import ROOT, ZERO, Trial, patch
from recovery_checks import read_model
from recovery_limits import instrument, measure
from recovery_clearance import protect
from recovery_gate import guarded, fit_gate


def leg(base, fraction):
    # Keep authored torque caps. Reweight only the tested leg, at the knee and sole. Merge equal arm pairs to respect eight regions.
    for region,part,k,d,m in [('right','Shoulder',4200,160,310),('otherElbow','Elbow',3500,95,230)]:
        base=patch(base,f"    region('{region}',['{part}B'],{k},{d},{m}),\n","")
        base=patch(base,f"['{part}A'],{k},{d},{m},effort",f"['{part}A','{part}B'],{k},{d},{m},effort")
    for label,part,k,d,m in [('knees','Shin',4800,180,340),('feet','Sole',3800,130,285)]:
        base=patch(base,f"region('{label}',['{part}A','{part}B'],{k},{d},{m})",
                   f"region('{label}A',['{part}A'],{k},{d},{m},{fraction}),region('{label}B',['{part}B'],{k},{d},{m})")
    return base


def trim(code):
    # Existing learned hip residual must never increase impaired leg effort.
    return patch(patch(code,"j.id==='hip'","j.id.startsWith('hip')"),
                 "trim ? .55 : j.effortWeight","trim ? .55*j.effortWeight : j.effortWeight")


def hinge(stock,upper):
    for field,old,new in [('constraint','2','1'),('limits','false','true'),('upper','2.9',str(upper))]:
        key='ragdoll.bone.6.'+field+' '
        stock=patch(stock,key+old+'\n',key+new+'\n')
    return stock


if __name__=='__main__':
    t=Trial(*[Path(x).resolve() for x in sys.argv[1:3]],ROOT/'out/p6-leg2')
    policy=read_model(ROOT/'evidence/p6/policy.json',t.lab/'lab.js')
    threshold=fit_gate(ROOT/'evidence/p6b/calibration.jsonl')
    original,stock=t.original,t.base
    for fraction,upper in [(.8,2.83),(.55,2.68),(.3,2.62),(.08,1.95)]:
        t.base=hinge(stock,upper)
        t.original=instrument(leg(original,fraction))
        for variant,actions in enumerate([ZERO,policy]):
            for mass,side in [(1.83,'A'),(2.43,'B'),(2.73,'A')]:
                label=f'{fraction}-{mass}-{variant}'
                row=t.run(label,mass,actions,side,dy=.0031,
                          transform=lambda code: protect(t.base,guarded(trim(code),threshold)))
                measurement=measure(t.out/(label+'.gz'),-2.9,upper)
                with (t.out/'angles.jsonl').open('a') as f:
                    f.write(json.dumps(dict(label=label,**measurement))+'\n')

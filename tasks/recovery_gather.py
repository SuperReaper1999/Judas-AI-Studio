"""Compare arm-first and torso-first gathering after identical physics landings."""
import sys
from pathlib import Path
from recovery import ROOT, Trial, patch
from recovery_checks import read_model
from recovery_falls import trial

if __name__=='__main__':
    engine,sdk=[Path(x).resolve() for x in sys.argv[1:3]]
    t=Trial(engine,sdk,ROOT/'out/p6-gather')
    game=ROOT/'out/p6-falls/game'
    original=t.original
    import shutil
    local=t.out/'game'
    # Reuse generated assets only. Never change the first fall project's script.
    shutil.copytree(game,local)
    game=local
    policy=read_model(ROOT/'evidence/p6/policy.json',t.lab/'lab.js')
    # Apply only during the passive-to-active gathering ramp.
    candidates=[(.25,1),(.5,1),(1,.25),(1,.5),(.5,.5)]
    scores=[]
    for i,(arm,core) in enumerate(candidates):
        base=patch(original,'for(const j of this.regions)regions.push(region(j.id,j.joints,j.stiffness*factor,j.damping,j.maxTorque*factor,j.effortWeight));',f"""for(const j of this.regions){{
   const upper=['left','right','elbow','otherElbow','palms'].includes(j.id);
   const early=upper ? {arm} : {core};
   const scale=Math.min(1,factor/early);
   regions.push(region(j.id,j.joints,j.stiffness*scale,j.damping,j.maxTorque*scale,j.effortWeight));
  }}""")
        root=t.out
        t.out=root/f'case-{i}'
        t.out.mkdir()
        result=trial(t,game,base,policy,60,60)
        scores.append(result)
        t.out=root
    assert len({r['fallDigest'] for r in scores})==1

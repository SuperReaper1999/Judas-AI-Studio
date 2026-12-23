"""Replay validation for the utility route at supported and blocked fences."""
import json
from pathlib import Path
from recovery import ROOT


def check(path,height,blocked):
    lines=path.read_text().splitlines()
    def rows(label):
        return [json.loads(s.split(' ',2)[2]) for s in lines if s.startswith('JS: '+label+' ')]
    phases=rows('phase')
    states=[p[1] for p in phases]
    motion=rows('motion')
    assert len(motion)>250 and all(m[0]==300+i for i,m in enumerate(motion))
    events=rows('contactEvent')
    out=dict(phases=phases,events=events,targetZ=motion[-1][-1],height=height)
    if blocked:
        assert states==['settle','approach','blocked'] and not events
        assert min(m[5] for m in motion)>1 and motion[-1][-1]==-8
    else:
        assert states==['settle','approach','flight','close','strike','complete']
        crossing=[m for m in motion if abs(m[5])<.30]
        assert crossing and all(not m[4] and m[2]>height for m in crossing)
        assert motion[-1][4] and motion[-1][-1]<-8.5
        event,=events
        assert event[0]==phases[-2][0]+22 and event[1]=='Strike' and abs(event[2]-.38)<.00001
        assert event[3:]==['palm',True] and motion[event[0]-300][-1]==-8
        out['minimumClearance']=min(m[2]-height for m in crossing)
    return out


if __name__=='__main__':
    for name,h,blocked in [('low',.65,False),('high',.96,False),('blocked',.81,True),
                           ('tall',1.25,True),('unseen',.81,False)]:
        print(json.dumps(dict(name=name,**check(ROOT/'out/p6-course'/name/'log',h,blocked))))

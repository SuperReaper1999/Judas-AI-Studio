"""Read back actual game evidence, including clip velocity and marker authority."""
import json
import hashlib
from recovery import ROOT, digest
from recovery_route_check import check

out=ROOT/'out/p6-combined'
def rows(p,key):
    return [json.loads(l.split(' ',2)[2]) for l in p.read_text().splitlines() if l.startswith('JS: '+key+' ')]

def trace(p):
    return hashlib.sha256('\n'.join(l for l in p.read_text().splitlines() if l.startswith('JS: ')).encode()).hexdigest()


def qualify():
    result={}
    for name,h,blocked in [('low',.65,False),('high',.96,False),('blocked',.81,True),
                           ('tall',1.25,True),('unseen',.81,False)]:
        p=out/name/'log'
        result[name]=check(p,h,blocked)
        reference=rows(p,'reference')
        assert reference and all(abs(v-{'Run':-4,'Walk':-2}[clip])<.001 for k,clip,v in reference)
        if not blocked:
            assert {r[1] for r in reference}=={'Run','Walk'}
    p=out/'unseen/log'
    feedback=rows(p,'feedback')
    assert len(feedback)>120 and all(0<=r[-1]<=1 for r in feedback)
    assert any(0<r[-1]<1 for r in feedback)
    rises=rows(p,'rise')
    result['palmN']=[sum(row[j] for row in rises[50:65])*4 for j in (5,6)]
    assert min(result['palmN'])>100
    assert rows(p,'fall')==rows(out/'previous/log','fall')
    assert rows(out/'previous/log','release') and not rows(out/'previous/log','motion')
    result['simulation']=trace(p)
    for api in ('opengl','vulkan'):
        assert trace(out/(api+'.log'))==result['simulation']
        log=(out/('editor-'+api+'.log')).read_text()
        assert all(s in log for s in ['failed=0','finished 0','JS: selected ReachA','JS: feedback ','JS: motion [300,'])
    result['sha256']={name:digest(out/name) for name in ('course1.mp4','course3.mp4','portable/judas',
                      'game/Assets/models/performer.judasmodel','game/Assets/scripts/lab.js',
                      'game/Scenes/studio.judas','unseen/route','game/Sources/LICENSE.txt')}
    print(json.dumps(result,indent=2))

if __name__=='__main__':
    qualify()

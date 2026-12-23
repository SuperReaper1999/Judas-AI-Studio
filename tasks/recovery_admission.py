"""Freeze the conservative admission test and run unseen asymmetric loads."""
import sys
from pathlib import Path
from recovery import ROOT, patch
from recovery_feedback import prepare, attempt, adapt
from recovery_closed import generate, gated

def controller(base):
    return patch(gated(base),"this.highHands=Math.max(r.body('PalmA').transform.position.y,r.body('PalmB').transform.position.y)>.2;","""const palmA=r.body('PalmA').transform.position.y;
     const palmB=r.body('PalmB').transform.position.y;
     this.highHands=Math.min(palmA,palmB)>.2 && Math.max(palmA,palmB)>=.30;""")

if __name__=='__main__':
    t,game=prepare(*[Path(x).resolve() for x in sys.argv[1:3]],'p6-admit')
    generate(t,game)
    scene=game/'Scenes/studio.judas'
    stock=scene.read_text()
    js=game/'Assets/scripts/lab.js'
    old=[(1.35,7)]+[(m,b) for m in (1.5,1.7,1.9,2.1,2.3,2.5,2.7,2.9,3.1) for b in (7,13)]
    fresh=[(m,b) for m in (1.6,1.8,2.0,2.2,2.4,2.6,2.8,3.0) for b in (7,13)]
    try:
        for name,code in [('stock',t.original),('reach',adapt(t.original)),('active',controller(t.original))]:
            js.write_text(code)
            for mass,bone in (old if name=='active' else [])+fresh:
                key=f'ragdoll.bone.{bone}.mass '
                scene.write_text(patch(stock,key+'1.35\n',key+str(mass)+'\n'))
                attempt(t,game,f'{name}-{mass}-{bone}')
    finally:
        scene.write_text(stock)
        js.write_text(controller(t.original))

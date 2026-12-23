"""Leave load-bearing shoulders in their authored gathering pose."""
from pathlib import Path
import sys
from recovery import patch
from recovery_feedback import prepare, attempt, adapt
from recovery_closed import generate
from recovery_admission import controller


def safe(base):
    code=patch(controller(base),'    if(facing<0){\n     let sides=',"""    const braced=Math.max(r.contactImpulse('ShoulderA',floor),r.contactImpulse('ShoulderB',floor))>.8;
    if(facing<0 && !braced){
     let sides=""")
    return patch(code,'this.highHands=Math.min','this.highHands=!braced && Math.min')


if __name__=='__main__':
    t,game=prepare(*[Path(x).resolve() for x in sys.argv[1:3]],'p6-shoulder')
    generate(t,game)
    scene=game/'Scenes/studio.judas'
    stock=scene.read_text()
    js=game/'Assets/scripts/lab.js'
    known=[(1.35,7)]+[(i/10,b) for i in range(15,32) for b in (7,13)]
    fresh=[(m,b) for m in (1.55,1.85,2.15,2.45,2.75,3.05) for b in (7,13)]
    try:
        for name,code in [('stock',t.original),('reach',adapt(t.original)),('active',safe(t.original))]:
            js.write_text(code)
            for mass,bone in (known if name=='active' else [])+fresh:
                key=f'ragdoll.bone.{bone}.mass '
                scene.write_text(patch(stock,key+'1.35\n',key+str(mass)+'\n'))
                attempt(t,game,f'{name}-{mass}-{bone}')
    finally:
        scene.write_text(stock)
        js.write_text(safe(t.original))

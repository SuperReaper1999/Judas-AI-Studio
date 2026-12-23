"""Freeze a height gate before testing intermediate sole loads."""
import sys
from pathlib import Path
from recovery import patch
from recovery_reach import adapt
from recovery_feedback import attempt, prepare
from recovery_layers import build, reach

def gated(base):
    code=patch(reach(base),"if(facing<0){a.speed=0;", """if(facing<0){
     this.highHands=Math.max(r.body('PalmA').transform.position.y,r.body('PalmB').transform.position.y)>.2;
     a.speed=0;""")
    return patch(code,'if(r.active && this.gather!==undefined','if(this.highHands && r.active && this.gather!==undefined')

def generate(t,game):
    t.raw=(game/'Sources/performer.gltf').read_text()
    t.recipe=(game/'Imports/performer.judasimport').read_text()
    build(t,game,150)

def compare(t,game):
    scene=game/'Scenes/studio.judas'
    stock=scene.read_text()
    js=game/'Assets/scripts/lab.js'
    conditions=[(1.35,7)]+[(m,b) for m in (1.7,2.1,2.5,2.9) for b in (7,13)]
    unseen=[(m,b) for m in (1.5,1.9,2.3,2.7,3.1) for b in (7,13)]
    try:
        for variant,code in [('stock',t.original),('reach',adapt(t.original)),('active',gated(t.original))]:
            js.write_text(code)
            for mass,bone in (conditions if variant=='active' else [])+unseen:
                key=f'ragdoll.bone.{bone}.mass '
                scene.write_text(patch(stock,key+'1.35\n',key+str(mass)+'\n'))
                attempt(t,game,f'{variant}-{mass}-{bone}')
    finally:
        scene.write_text(stock)
        js.write_text(gated(t.original))

if __name__=='__main__':
    t,game=prepare(*[Path(x).resolve() for x in sys.argv[1:3]],'p6-closed')
    generate(t,game)
    compare(t,game)

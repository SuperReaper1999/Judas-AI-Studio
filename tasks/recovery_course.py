"""Authored post-recovery route. All heights use the same character script."""
import sys
import shutil
from pathlib import Path
from recovery import ROOT, Trial, patch
from recovery_checks import play

def box(index,label,z,xhalf,yhalf,zhalf,dynamic=False):
    return f"""
object {index} "{label}"
  position 0 {yhalf} {z}
  rotation 1 0 0 0
  scale 1 1 1
  render box
  render.half-extents {xhalf} {yhalf} {zhalf}
  render.radius 0.5
  render.color 0.62 0.33 0.13
  render.alpha 1
  render.secondary-color 0.62 0.33 0.13
  render.secondary-alpha 1
  render.mesh-asset ""
  render.texture-asset ""
  body {'dynamic' if dynamic else 'static'} box
  body.half-extents {xhalf} {yhalf} {zhalf}
  body.radius 0.5
  body.mass 4
  body.friction 0.6
  body.restitution 0
  body.initial-velocity 0 0 0
  body.managed false
  body.compound-count 0
end
"""

def course(stock,height,block=False):
    return stock+box(20,'Fence',-4,2,height/2,.075)+box(30,'Dummy',-8,.55,.7,.35,True)+(box(21,'Crate',-5.35,1,.6,.45) if block else '')

def route(code):
    code=patch(code,' fixedUpdate(dt){',Path(__file__).with_name('course.js.in').read_text()+' fixedUpdate(dt){')
    start=code.index('   if(k===this.done+22)')
    end=code.index('   return;',start)
    code=code[:start]+'   this.route(k,p,m,a,e,dt);\n'+code[end:]
    return patch(code,'x:2.43,y:1.25,z:-1.12','x:4.1,y:1.8,z:this.actor.transform.position.z-1.8')

if __name__=='__main__':
    t=Trial(*[Path(x).resolve() for x in sys.argv[1:3]],ROOT/'out/p6-course')
    game=t.out/'game'
    shutil.copytree(ROOT/'out/p6-closed/game',game)
    js=game/'Assets/scripts/lab.js'
    js.write_text(route(js.read_text()))
    scene=game/'Scenes/studio.judas'
    stock=scene.read_text()
    for name,height,block in [('low',.65,False),('high',.96,False),('blocked',.81,True),('tall',1.25,False),('unseen',.81,False)]:
        scene.write_text(course(stock,height,block))
        play(t,game,t.out,name,'ACTION strike 1 20 23\n',840)
        print(name,[l for l in (t.out/name/'log').read_text().splitlines() if l.startswith(('JS: phase ','JS: contactEvent '))],flush=True)

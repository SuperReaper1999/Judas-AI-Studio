"""Build the integrated interactive course from public SDK assets."""
import json
import shutil
import sys
from pathlib import Path
from recovery import ROOT, Trial, patch
from recovery_checks import play
from recovery_course import course, route
from recovery_shoulder import safe
from recovery_route_check import check


def motion(base):
    code=route(base)
    code=patch(code,"{clip='Run';vz=-2.9;}","{clip=mode==='approach'?'Run':'Walk';}")
    code=patch(code,"a.loop=clip==='Run'||clip==='Idle';","a.loop=clip==='Run'||clip==='Walk'||clip==='Idle';")
    code=patch(code,"  m.velocity={x:0,y:vy,z:vz};\n  const sample=a.advance(dt);","""  const sample=a.advance(dt);
  if(clip==='Run'||clip==='Walk'){
   vz=sample.motion.translation.z/dt;
   console.log('reference '+JSON.stringify([k,clip,vz]));
  }
  m.velocity={x:0,y:vy,z:vz};""")
    return code


if __name__=='__main__':
    t=Trial(*[Path(x).resolve() for x in sys.argv[1:3]],ROOT/'out/p6-combined')
    game=t.out/'game'
    shutil.copytree(ROOT/'out/p6-shoulder/game',game)
    js=game/'Assets/scripts/lab.js'
    js.write_text(motion(safe(t.original)))
    scene=game/'Scenes/studio.judas'
    stock=patch(scene.read_text(),'bone.13.mass 1.35\n','bone.13.mass 1.7\n')
    for name,h,blocked in [('low',.65,False),('high',.96,False),('blocked',.81,True),('tall',1.25,True),('unseen',.81,False)]:
        scene.write_text(course(stock,h,blocked))
        play(t,game,t.out,name,'ACTION strike 1 20 23\n',840)
        print(name,check(t.out/name/'log',h,blocked or h>1.05),flush=True)

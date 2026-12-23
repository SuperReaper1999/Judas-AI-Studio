"""Force-limited arm feedback on the stock flat support plane."""
import json
import sys
from pathlib import Path
from recovery import Trial, ROOT, patch
from recovery_checks import play
from recovery_falls import evaluate
from recovery_reach import adapt
import shutil

def controller(base,gain):
    code=adapt(base)
    return patch(code,'  if(this.gather!==undefined && this.gather<60){',"""
  if(r.active && this.gather!==undefined && !this.aborted && !this.blocked && k<75){
   const ground=world.entity('1');
   for(const side of ['A','B']){
    const palm=r.body('Palm'+side),arm=r.body('Shoulder'+side),fore=r.body('Elbow'+side);
    const pos=palm.transform.position;
    const load=r.contactImpulse('Palm'+side,ground);
    const factor=Math.min(1,this.gather/30,(75-k)/20);
    const f=load>0 ? 0 : factor*Math.max(0,Math.min(GAIN,(pos.y-.032)*GAIN*5+palm.velocity.y*GAIN*.12));
    if(f>0){
     for(const joint of ['Shoulder','Elbow']){
      const child=joint==='Shoulder' ? arm : fore;
      const parent=joint==='Shoulder' ? r.body('Pivot') : arm;
      const anchor=a.jointTransform(joint+side,'world').position;
      const x=f*(pos.z-anchor.z),z=-f*(pos.x-anchor.x);
      const scale=Math.min(1,(joint==='Shoulder'?100:65)/(Math.hypot(x,z)+1e-9));
      child.applyTorque({x:x*scale,y:0,z:z*scale});
      parent.applyTorque({x:-x*scale,y:0,z:-z*scale});
     }
    }
    console.log('feedback '+JSON.stringify([k,this.gather,side,pos.y,load,f]));
   }
  }
  if(this.gather!==undefined && this.gather<60){""".replace('GAIN',str(gain)))

def attempt(t,game,name):
    play(t,game,t.out,name,'ACTION strike 1 20 23\n',840)
    path=t.out/name/'log'
    try:
        row=evaluate(path)
    except AssertionError:
        row={'outcome':'rejected'}
    lines=path.read_text().splitlines()
    rises=[json.loads(l[9:]) for l in lines if l.startswith('JS: rise ')]
    row['bilateral']=sum(min(p[5:7])>.5 for p in rises[40:90])
    row['name']=name
    print(name,row['outcome'],row['bilateral'],row.get('release'),flush=True)
    with (t.out/'records.jsonl').open('a') as f:f.write(json.dumps(row)+'\n')

def prepare(engine,sdk,name):
    t=Trial(engine,sdk,ROOT/'out'/name)
    game=t.out/'game'
    src=ROOT/'out/p6-reach/lab-fall'
    assert (src/'Assets/scripts/lab.js').read_text()==adapt(t.original)
    shutil.copytree(src,game)
    return t,game

def batch(t,game,gain,conditions):
    scene=game/'Scenes/studio.judas'
    stock=scene.read_text()
    (game/'Assets/scripts/lab.js').write_text(controller(t.original,gain))
    try:
        for mass,bone in conditions:
            key=f'ragdoll.bone.{bone}.mass '
            scene.write_text(patch(stock,key+'1.35\n',key+str(mass)+'\n'))
            attempt(t,game,f'{gain}-{mass}-{bone}')
    finally:
        scene.write_text(stock)

if __name__=='__main__':
    t,game=prepare(*[Path(x).resolve() for x in sys.argv[1:3]],'p6-force')
    for gain in (100,300,600):
        batch(t,game,gain,[(1.35,7),(1.7,13),(2.1,7),(2.1,13),(2.5,7),(2.5,13),(2.9,7),(2.9,13),(1.7,7)])

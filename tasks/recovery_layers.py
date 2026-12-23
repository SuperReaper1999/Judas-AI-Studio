"""On contact loss blend each unloaded elbow toward an open target."""
import subprocess
import json
import sys
from pathlib import Path
from recovery import patch
from recovery_feedback import attempt, prepare
from recovery_reach import adapt
from recovery_reach import clips

def reach(base):
    return patch(adapt(base),'  if(this.gather!==undefined && this.gather<60){',"""
  if(r.active && this.gather!==undefined && !this.aborted && k<61){
   for(const side of ['A','B']){
    const hand=r.body('Palm'+side);
    const load=r.contactImpulse('Palm'+side,world.entity('1'));
    const phase=Math.min(1,this.gather/15,(60-k)/24);
    const error=hand.transform.position.y-.032;
    const desired=load>0 ? 0 : Math.max(0,Math.min(1,4*error+.09*hand.velocity.y))*phase;
    const prior=this.state[side]??0;
    const weight=k===60 ? 0 : prior+Math.max(-.08,Math.min(.08,desired-prior));
    this.state[side]=weight;
    if(k===60)a.removeLayer(side);
    else a.layer(side,{clip:'Open',mask:['Elbow'+side,'Palm'+side],weight:weight,speed:0,time:0});
    console.log('feedback '+JSON.stringify([k,this.gather,side,error,load,weight]));
   }
  }
  if(this.gather!==undefined && this.gather<60){""")

def build(t,game,angle):
    # Append an independent Open pose from a copy of the unmodified Rise animation.
    src=game/'Sources/performer.gltf'
    recipe=game/'Imports/performer.judasimport'
    raw=json.loads(t.raw)
    raw['animations']=[a for a in raw['animations'] if a['name']!='ReachAB']
    meta=json.loads(t.recipe)
    meta['clips']=[a for a in meta['clips'] if a['name']!='ReachAB']
    src.write_text(json.dumps(raw))
    recipe.write_text(json.dumps(meta))
    clips(game,angle)
    raw=json.loads(src.read_text())
    meta=json.loads(recipe.read_text())
    for items in (raw['animations'],meta['clips']):
        items[-3:]=[items[-1]]
        items[-1]['name']='Open'
    meta['clips'][-1]['sourceClip']='Open'
    raw['animations'].append(json.loads(t.raw)['animations'][-1])
    meta['clips'].append(json.loads(t.recipe)['clips'][-1])
    src.write_text(json.dumps(raw))
    recipe.write_text(json.dumps(meta))
    with (t.out/f'cook-{angle}.json').open('w') as log:
        subprocess.run([t.sdk/'judas_model_import_cli','--recipe',recipe],stdout=log,check=True,env=t.env,timeout=90)

if __name__=='__main__':
    t,game=prepare(*[Path(x).resolve() for x in sys.argv[1:3]],'p6-layers')
    t.raw=(game/'Sources/performer.gltf').read_text()
    t.recipe=(game/'Imports/performer.judasimport').read_text()
    (game/'Assets/scripts/lab.js').write_text(reach(t.original))
    scene=game/'Scenes/studio.judas'
    stock=scene.read_text()
    for angle in (90,150,-40):
        build(t,game,angle)
        for mass,bone in [(1.35,7),(1.7,13),(2.1,7),(2.1,13),(2.5,7),(2.5,13),(2.9,7),(2.9,13),(1.7,7)]:
            key=f'ragdoll.bone.{bone}.mass '
            scene.write_text(patch(stock,key+'1.35\n',key+str(mass)+'\n'))
            attempt(t,game,f'{angle}-{mass}-{bone}')
    scene.write_text(stock)

"""Select a short reach after a supported face-down landing, before the press."""
import base64
import copy
import json
import subprocess
import sys
from pathlib import Path
from recovery import ROOT, Trial, patch
from recovery_checks import play
from recovery_falls import evaluate
from recovery_press import adjust


def clips(game, angle):
    src=game/'Sources/performer.gltf'
    recipe=game/'Imports/performer.judasimport'
    g=json.loads(src.read_text())
    meta=json.loads(recipe.read_text())
    header,data=g['buffers'][0]['uri'].split(',',1)
    buf=bytearray(base64.b64decode(data))
    for sides in ('A','B','AB'):
        temp=copy.deepcopy(g)
        for side in sides:
            adjust(temp,angle,side)
        pose=base64.b64decode(temp['buffers'][0]['uri'].split(',',1)[1])
        clip=next(a for a in temp['animations'] if a['name']=='Rise')
        clip['name']='Reach'+sides
        for c in clip['channels']:
            name=g['nodes'][c['target']['node']]['name']
            if name[:-1] not in ('Elbow','Palm') or name[-1] not in sides:continue
            sampler=clip['samplers'][c['sampler']]
            acc=dict(g['accessors'][sampler['output']])
            view=dict(g['bufferViews'][acc['bufferView']])
            start=view['byteOffset']
            view['byteOffset']=len(buf)
            buf.extend(pose[start:start+view['byteLength']])
            acc['bufferView']=len(g['bufferViews'])
            g['bufferViews'].append(view)
            sampler['output']=len(g['accessors'])
            g['accessors'].append(acc)
        g['animations'].append(clip)
        meta['clips'].append(dict(name=clip['name'],sourceClip=clip['name'],loop=False,events=[]))
    g['buffers'][0].update(uri=header+','+base64.b64encode(buf).decode(),byteLength=len(buf))
    src.write_text(json.dumps(g))
    recipe.write_text(json.dumps(meta))


def adapt(base):
    # Project relative joint rotation onto local X. Sign is invariant under q -> -q.
    return patch(base,"    console.log('selected '+this.chosen);","""    if(facing<0){
     let sides='';
     for(const side of ['A','B']){
      const p=r.body('Shoulder'+side).transform.rotation;
      const c=r.body('Elbow'+side).transform.rotation;
      const x=p.w*c.x-p.x*c.w-p.y*c.z+p.z*c.y;
      const w=p.w*c.w+p.x*c.x+p.y*c.y+p.z*c.z;
      if(x*w<0)sides+=side;
     }
     if(sides)this.chosen='Reach'+sides;
    }
    console.log('selected '+this.chosen);""")


def main(engine,sdk):
    t=Trial(engine,sdk,ROOT/'out/p6-reach')
    game=t.out/'lab-fall'
    subprocess.run([sys.executable,'-B',t.lab/'generate.py',game,'fall'],env=t.env,check=True)
    records=[json.loads(l) for l in (ROOT/'out/p6-elbow/results.jsonl').read_text().splitlines()]
    angle=min((r['angle'] for r in records if r['kick']==60 and r['outcome']=='walk' and min(r['loads'])>100),key=abs)
    clips(game,angle)
    with (t.out/'cook.json').open('w') as log:
        subprocess.run([sdk/'judas_model_import_cli','--recipe',game/'Imports/performer.judasimport'],stdout=log,check=True,env=t.env,timeout=90)
    project=game/'lab.judasproj'
    data=json.loads(project.read_text())
    data['data']['exportScenes']=['Scenes/studio.judas']
    project.write_text(json.dumps(data,indent=2)+'\n')
    js=game/'Assets/scripts/lab.js'
    for kick in (58,62,56,64,60):
        js.write_text(adapt(patch(t.original,'35 : -60','35 : -'+str(kick))))
        name='kick'+str(kick)
        play(t,game,t.out,name,'ACTION strike 1 20 23\n',840)
        path=t.out/name/'log'
        selected=[l for l in path.read_text().splitlines() if l.startswith('JS: selected')]
        result=evaluate(path)
        control=next(r for r in records if r['angle']==0 and r['kick']==kick)
        assert result['fallDigest']==control['fallDigest']
        print(kick,selected,result['outcome'],flush=True)
        with (t.out/'adaptive.jsonl').open('a') as f:
            f.write(json.dumps(dict(result,selected=selected,kick=kick))+'\n')


if __name__=='__main__':
    main(*[Path(x).resolve() for x in sys.argv[1:3]])

"""Evaluate symmetric preparation as an alternative for asymmetric loads."""
from pathlib import Path
import json
import subprocess
import sys
from recovery import Trial, ROOT, patch
from recovery_checks import play
from recovery_reach import clips
from recovery_falls import evaluate

def sweep(engine,sdk):
    t=Trial(engine,sdk,ROOT/'out/p6-flex')
    game=t.out/'game'
    for angle in [30,60,90]:
        subprocess.run([sys.executable,'-B',t.lab/'generate.py',game,'fall'],env=t.env,check=True)
        clips(game,angle)
        with (t.out/f'cook-{angle}.json').open('w') as log:
            subprocess.run([sdk/'judas_model_import_cli','--recipe',game/'Imports/performer.judasimport'],stdout=log,check=True,env=t.env,timeout=90)
        js=game/'Assets/scripts/lab.js'
        js.write_text(patch(t.original,"'BackRise' : 'Rise'","'BackRise' : 'ReachAB'"))
        scene=game/'Scenes/studio.judas'
        stock=scene.read_text()
        for mass,bone in [(1.35,7)]+[(m,b) for m in (1.7,2.1,2.5,2.9) for b in (7,13)]:
            key=f'ragdoll.bone.{bone}.mass '
            scene.write_text(patch(stock,key+'1.35\n',key+str(mass)+'\n'))
            name=f'{angle}-{mass}-{bone}'
            play(t,game,t.out,name,'ACTION strike 1 20 23\n',840)
            path=t.out/name/'log'
            try:
                row=evaluate(path)
            except AssertionError:
                row=dict(outcome='rejected')
            print(name,row['outcome'],flush=True)
            with (t.out/'grid.jsonl').open('a') as f:
                f.write(json.dumps(dict(angle=angle,mass=mass,bone=bone,**row))+'\n')

if __name__=='__main__':
    sweep(*[Path(x).resolve() for x in sys.argv[1:3]])

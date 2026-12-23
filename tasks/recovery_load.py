"""Hold the strike fixed and vary one sole before the actual fall."""
import json
import os
from pathlib import Path
import sys
from types import SimpleNamespace
from recovery import ROOT, patch
from recovery_checks import play
from recovery_falls import evaluate
from recovery_reach import adapt

engine,sdk=[Path(x).resolve() for x in sys.argv[1:3]]
out=ROOT/'out/p6-reach'
game=out/'lab-fall'
js=game/'Assets/scripts/lab.js'
scene=game/'Scenes/studio.judas'
stock=scene.read_text()
base=(engine/'tests/recovery_lab/lab.js').read_text()
assert js.read_text()==adapt(base)
t=SimpleNamespace(out=out,sdk=sdk,env=dict(os.environ,XDG_CACHE_HOME=str(out/'cache'),XDG_CONFIG_HOME=str(out/'config'),XDG_DATA_HOME=str(out/'data'),SDL_AUDIODRIVER='dummy'))
try:
    for mass in (1.7,2.1,2.5,2.9):
        for bone in (7,13):
            key=f'ragdoll.bone.{bone}.mass '
            scene.write_text(patch(stock,key+'1.35\n',key+str(mass)+'\n'))
            pair=[]
            for i,code in enumerate((base,adapt(base))):
                js.write_text(code)
                name=f'load-{bone}-{mass}-{i}'
                play(t,game,out,name,'ACTION strike 1 20 23\n',840)
                path=out/name/'log'
                try:
                    result=evaluate(path)
                except AssertionError:
                    result={'outcome':'rejected'}
                pair.append(result)
            print(mass,bone,*[r['outcome'] for r in pair],flush=True)
            with (out/'masses.jsonl').open('a') as f:
                f.write(json.dumps(dict(mass=mass,bone=bone,pair=pair))+'\n')
finally:
    js.write_text(adapt(base))
    scene.write_text(stock)

"""Fresh impulse holdouts, negative controls and automated Play (synthetic strike)."""
import json
import os
from pathlib import Path
import subprocess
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
base=(engine/'tests/recovery_lab/lab.js').read_text()
assert js.read_text()==adapt(base)
env=dict(os.environ,XDG_CACHE_HOME=str(out/'cache'),XDG_CONFIG_HOME=str(out/'config'),XDG_DATA_HOME=str(out/'data'),SDL_AUDIODRIVER='dummy')
env.pop('JUDAS_TEST_SCRIPT',None)
t=SimpleNamespace(out=out,sdk=sdk,env=env)
try:
    for kick in [57,59,61,63,65,55]:
        pair=[]
        for i,code in enumerate((base,adapt(base))):
            js.write_text(patch(code,'35 : -60','35 : -'+str(kick)))
            name=f'fresh-{kick}-{i}'
            play(t,game,out,name,'ACTION strike 1 20 23\n',840)
            path=out/name/'log'
            result=evaluate(path)
            pair.append(result)
        assert pair[0]['fallDigest']==pair[1]['fallDigest']
        print(kick,*[r['outcome'] for r in pair],flush=True)
        with (out/'fresh.jsonl').open('a') as f:
            f.write(json.dumps(dict(kick=kick,pair=pair))+'\n')
    js.write_text(adapt(base))
    for name,extra in [('backward','run'),('side','jump'),('chest','run jump')]:
        keys='ACTION strike 1 20 23\n'+''.join(f'ACTION {action} 1 15 24\n' for action in extra.split())
        play(t,game,out,name,keys,840)
        print(name,evaluate(out/name/'log'),flush=True)
    js.write_text(patch(adapt(base),"if(input.pressed('strike'))","if(k===20 || input.pressed('strike'))"))
    for api in ('opengl','vulkan'):
        prefix=str(out/('play-'+api))
        for ext in ('.0.play','.0.resident','.0.drive','.1.quit'):
            Path(prefix+ext).touch()
        with open(prefix+'.log','w') as log:
            subprocess.run([sdk/'judas_editor',game/'lab.judasproj'],cwd=out,timeout=140,check=True,
                           env=dict(env,JUDAS_GRAPHICS=api,JUDAS_EDITOR_AUTOTEST=prefix,JUDAS_EDITOR_AUTOTEST_PLAY_CYCLES='1',JUDAS_WINDOW_SIZE='1280x720'),
                           stdout=log,stderr=subprocess.STDOUT)
        text=Path(prefix+'.log').read_text()
        assert all(s in text for s in ['failed=0','finished 0','JS: selected ReachB','JS: motor [300,'])
        print(api,'editor passed',flush=True)
finally:
    js.write_text(adapt(base))

"""Exercise typed selections through the panel and explicit enablement in the SDK."""
import os
from pathlib import Path
import subprocess as sp
import sys

sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'worker'))
import bind
from bindings import resolve, CATALOG

sdk,root=map(lambda x: Path(x).resolve(),sys.argv[1:])
bind.guard(root.parent)
root.mkdir()
args=bind.build(sdk,root)
sp.run([*args,'tests/bind.c','-o',root/'choose'],check=True)
for api in ('opengl','vulkan'):
    base=root/api
    env=dict(os.environ,STUDIO_BINDINGS_DIR=str(root),JUDAS_EDITOR_PLUGIN=str(root/'bindings.so'),
             JUDAS_GRAPHICS=api,JUDAS_EDITOR_AUTOTEST=str(base),JUDAS_EDITOR_AUTOTEST_PLUGIN='counter',
             XDG_DATA_HOME=str(root/'data'),XDG_CONFIG_HOME=str(root/'config'),SDL_AUDIODRIVER='dummy')
    with (root/(api+'.log')).open('w') as log:
        sp.run([sdk/'judas_editor',sdk/'projects/ai_workshop/AI_Workshop.judasproj'],cwd=root,
               env=env,stdout=log,stderr=log,check=True,timeout=120)
    text=(root/(api+'.log')).read_text()
    assert 'plugin panel docked: PASS' in text and 'ABI 1 leaves document unchanged: PASS' in text
for task,clicks in [('Lane',['Change task','Scale 1','accelerationX']),('Hinge',['Input 1','Scale 1'])]:
    folder=root/task
    folder.mkdir()
    sp.run([root/'choose',*clicks,'Save bindings'],env=dict(os.environ,STUDIO_BINDINGS_DIR=str(folder)),check=True)
    record=(folder/'selection').read_text()
    name,spec=bind.decode(record)
    assert name==task and spec['inputs'][0]['scale']==.5
    if task=='Hinge':
        assert spec['inputs'][0]['source']=='sinTilt'
    else:
        assert spec['output']['limit']==3
    for bad in ('old '+record.split(' ',1)[1],bind.fingerprint+' 0 1 1 0 0 0'):
        try:
            bind.decode(bad)
        except ValueError:
            continue
        raise AssertionError('accepted stale or duplicate binding')
    spec['inputs'][0]['unit']='kg'
    try:
        resolve(spec,*CATALOG[name])
    except ValueError:
        pass
    else:
        raise AssertionError('accepted wrong unit')
    bind.materialize(sdk,folder,True)

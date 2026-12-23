"""Use a fresh evidence prefix. Invoke through the workspace guard under X11."""
from pathlib import Path
import json
import os
import subprocess
import sys

root = Path(__file__).resolve().parents[1]
sys.path.insert(0,str(root))
import launch

sdk, kit, editor = [Path(arg).resolve() for arg in sys.argv[1:4]]
prefix = sys.argv[4]
fixture = sdk/'projects/ai_workshop/AI_Workshop.judasproj'
scene = fixture.parent/'Scenes/main.judas'
before = (scene.read_bytes(),fixture.read_bytes())
entry = dict(launch.build(sdk,kit),id='worker')
baseline = json.loads((root/'evidence/p2/report.json').read_text())
reference = None
for api in ('opengl','vulkan'):
    name = prefix+'-'+api
    folder = root/'out'/name
    folder.mkdir()
    for mode in ('worker-cancel','worker-restore','worker'):
        experiment = name if mode != 'worker' else name+'-pause'
        run = root/'out'/experiment
        env = launch.environment(sdk,entry,experiment)
        env.update(SDL_AUDIODRIVER='dummy',SDL_VIDEODRIVER='x11',JUDAS_GRAPHICS=api,
                   JUDAS_EDITOR_AUTOTEST_PLAY_CYCLES='1',JUDAS_EDITOR_AUTOTEST=str(folder/mode),
                   JUDAS_EDITOR_AUTOTEST_PLUGIN=mode)
        for key in ('DATA','CONFIG','CACHE','STATE'):
            env['XDG_'+key+'_HOME'] = str(folder/key)
        log = folder/(mode+'.log')
        with log.open('w') as stream:
            subprocess.run([editor,fixture], env=env, cwd=folder, stdout=stream, stderr=stream,
                           timeout=180, check=True)
        assert before == (scene.read_bytes(),fixture.read_bytes())
        assert 'worker and unchanged scene: PASS' in log.read_text()
        data = json.loads((run/'checkpoint.json').read_text())['data']
        if mode == 'worker-cancel':
            assert 0 < len(data['records']) < 1920
            (folder/'cancelled.json').write_text(json.dumps(data))
        else:
            results = json.loads((run/'result.json').read_text())
            assert all(results[key]==baseline[key] for key in ('policies','validation','winner','scores'))
            assert len(data['records']) == 2570
            if reference is None:
                reference = data['records']
            assert reference == data['records']
        print(api, mode, len(data['records']), flush=True)

"""Run from the Studio root with a packaged SDK and a fresh ignored run directory."""
import json
from pathlib import Path
import shutil
import subprocess
import sys

root = Path(__file__).resolve().parents[1]
sdk, run = [Path(x).resolve() for x in sys.argv[1:]]
kit = sdk/'share/judas/editor-plugin/v1'
run.mkdir()
for script, folder in [('offline.sh','drop'), ('worker.sh','jobs')]:
    subprocess.run(['bash',root/'portability'/script,sdk,run/folder],check=True,timeout=300)

# Exercise the actual training launcher in an isolated tree so existing sessions are untouched.
stage=run/'tasks'
stage.mkdir()
for path in ['LICENSE','NOTICE','train.py','tasks/axis.json','evidence/p5/locked.json','tests/train.py']:
    (stage/path).parent.mkdir(exist_ok=True,parents=True)
    shutil.copyfile(root/path,stage/path)
for path in ['plugin','worker']:
    shutil.copytree(root/path,stage/path,ignore=shutil.ignore_patterns('__pycache__'))
(stage/'out').mkdir()
subprocess.run([sys.executable,'-B',stage/'tests/train.py',sdk,kit,sdk/'judas_editor','check'],
               cwd=stage,check=True,timeout=600)

for folder, name in [('drop','ai-studio'),('jobs','ai-studio.lane'),('tasks','ai-studio.tasks')]:
    bundle=run/folder/'out'/name
    for file,original in [('LICENSE',root/'LICENSE'),('NOTICE',root/'NOTICE'),('JUDAS-MIT.txt',sdk/'LICENSE')]:
        assert (bundle/file).read_bytes()==original.read_bytes()
    entry,=json.loads(subprocess.check_output([sys.executable,'-B',kit/'bundle.py',bundle]))
    assert entry['id']==name
    assert set(json.loads((bundle/'plugin.json').read_text()))=={'schema','id','version'}
    print(name,'licence and manifest PASS')

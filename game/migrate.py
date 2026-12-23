"""Exercise an explicitly approved, single-source transition to authored gains."""
import hashlib
import json
import os
from pathlib import Path
import subprocess as sp
import sys

sdk, root = [Path(s).resolve() for s in sys.argv[1:3]]
slot, = (root/'data').glob('judas/games/*/Saves/Slots/test-lane.save')
original = hashlib.sha256(slot.read_bytes()).hexdigest()
# Pinned to this reviewed fixture revision only. Never trust an incoming hash.
transition = dict(format=1, compatibility='studio-lane', version=1,
                  sources=[dict(content='77d1e5518c063ed2ba8925a2bd2d093db5a0e29fad7dc8a5a3943b0dca2bd241',
                                compatibility='', version=0)],
                  steps=[{'from':0,'to':1,'operations':[
                      dict(kind='script',entity=1,slot=1,patch=[
                          dict(op='test',path='/id',value='search43-v1')])]}])
path=root/'transition.json'
path.write_text(json.dumps(transition))
invalid=root/'incompatible.json'
invalid.write_text(json.dumps(dict(json.loads(Path('evidence/p2/locked.json').read_text()),version=2)))
if '--resume-export' not in sys.argv:
    sp.run([sys.executable,'-B','game/export.py',sdk,root/'updated',invalid,'0','0',path],check=True)
game=root/'updated-game'
sp.run([sdk/'judas_save','migrate',game/'game.judasproj',slot.parent,
        'test-lane','test-updated'],check=True)
route=game/'resume.txt'
route.write_text((root/'play-learned/load.txt').read_text().replace('test-lane','test-updated'))
env=dict(os.environ, XDG_DATA_HOME=str(root/'data'),XDG_CONFIG_HOME=str(root/'config'),
         XDG_STATE_HOME=str(root/'state'), SDL_AUDIODRIVER='dummy',JUDAS_GRAPHICS='opengl',
         JUDAS_TEST_SCRIPT=str(route))
with (game/'log').open('w') as log:
    sp.run([game/'judas'],cwd=game,env=env,timeout=60,stdout=log,stderr=log,check=True)
assert hashlib.sha256(slot.read_bytes()).hexdigest()==original
text=(game/'log').read_text().split('JS: RESUME ')[1]
assert json.loads(text.splitlines()[0])==dict(tick=27,held=0,id='authored',u=0)
rows=[json.loads(line[9:]) for line in text.splitlines() if line.startswith('JS: LANE ')]
assert rows[0][0]==27 and rows[-1][6]>=30
for tick,x,v,error,u,dt,held,name in rows:
    assert name=='authored' and abs(u-max(-1,min(1,4*error-2*v)))<1e-5
print('PASS migrated slot, authored control and preserved original',original)

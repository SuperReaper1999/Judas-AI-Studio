"""Generate the 2.46 kg weak-side regression for the regular SDK launch checks."""
import json
import sys
from pathlib import Path
from recovery import Trial, ROOT, patch, script
from recovery_gate import guarded, fit_gate
from recovery_checks import read_model, play
from recovery_clearance import protect

engine,sdk=[Path(x).resolve() for x in sys.argv[1:3]]
t=Trial(engine,sdk,ROOT/'out/p6-guard')
policy=read_model(ROOT/'evidence/p6/policy.json',t.lab/'lab.js')
threshold=fit_gate(ROOT/'evidence/p6b/calibration.jsonl')
project=t.game/'lab.judasproj'
data=json.loads(project.read_text())
data['data']['exportScenes']=['Scenes/studio.judas']
project.write_text(json.dumps(data,indent=2)+'\n')
t.scene.write_text(patch(t.base,'bone.7.mass 1.35\n','bone.7.mass 2.46\n'))
base=patch(t.original,"input.held('jump') ? .5 : 1","input.held('jump') ? .5 : 0.5")
t.js.write_text(protect(t.scene.read_text(),guarded(script(base,policy),threshold)))
play(t,t.game,t.out,'learned')

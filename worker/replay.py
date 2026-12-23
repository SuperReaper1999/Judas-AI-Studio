"""Replay logged controls through a cold SDK runner, then visualize samples in Judas."""
import json
from pathlib import Path
import subprocess
import sys
import zlib

sdk, run, out = [Path(arg).resolve() for arg in sys.argv[1:]]
out.mkdir()
report = json.loads((run/'report.json').read_text())
trace = json.loads((run/'worst.json').read_text())
rows = (json.loads(line) for line in zlib.decompress((run/'episodes.z').read_bytes()).splitlines())
matches = [record for record in rows if record[0] == report['winner'] and
           record[2]['seed'] == report['worst']['seed']]
assert len(matches) == 1 and matches[0][3] == trace
expected = [trace[0]] + [pair[1] for pair in trace[1:]]
requests = ['reset %d 2 .5 3 4 .1 .1 6 600 60' % report['worst']['seed']]
for before, (action, after) in zip(expected, trace[1:]):
    requests.append('step %s %s' % (before.split()[1], action))
response = subprocess.run([sdk/'judas_physics_runner','--axis-v1'], check=True, timeout=15,
    input='\n'.join(requests+['close','']),capture_output=True,text=True)
assert response.stdout.splitlines() == ['axis-v1 120',*expected,'closed']
print('Exact original, reset and cold action replay', len(expected), 'observations', flush=True)

# Simple visual player for logged samples. No inference or physics in this layer.
assets = out/'Assets'
assets.mkdir()
(out/'Scenes').mkdir()
project = out/'Lane.judasproj'
project.write_text('''JudasProject 1
name "Setpoint replay"
editor-2d "true"
startup-scene "Scenes/lane.judas"
assets-dir "Assets"
scenes-dir "Scenes"
saves-dir "Saves"
''')
script_id = 'c0ba146753964c2f884862217cdead01'
(assets/'replay.js.judasmeta').write_text(f'JudasAssetMeta 1\nid "{script_id}"\ntype script\nsource ""\n')
values = [float(row.split()[2]) for row in expected]
goal = float(expected[0].split()[4])
(assets/'replay.js').write_text("""import {entity, world} from 'judas';
const samples = """+json.dumps(values)+""";
export default class {
    presentationUpdate() {
        world.setView({position:{x:0,y:0,z:20}, rotation:{w:1,x:0,y:0,z:0}},
                      60, {projection:'orthographic',height:12,near:.01,far:100});
    }
    destroy() { world.clearView(); }
    fixedUpdate(dt) {
        this.elapsed = (this.elapsed || 0) + dt;
        const i = Math.min(samples.length-1, Math.floor(this.elapsed*20));
        const marker = entity("1");
        const t = marker.transform;
        t.position.x = samples[i]*3;
        marker.transform = t;
    }
}
""")
def sprite(i,name,x,y,w,h,color,layer,extra=''):
    spec = json.dumps(dict(version=1,size=[w,h],pivot=[.5,.5],rect=[0,0,1,1],tint=[1,1,1,1],
                           flipX=False,flipY=False,nearest=True,pixelSnap=False,alphaPick=True,
                           ySort=False,sortingLayer=layer,order=0),separators=(',',':'))
    return f'''object {i} "{name}"
  position {x} {y} 0
  rotation 1 0 0 0
  scale 1 1 1
  render sprite
  render.half-extents 0.5 0.5 0.5
  render.radius 0.5
  render.color {color}
  render.alpha 1
  render.secondary-color 0.8 0.8 0.8
  render.secondary-alpha 1
  render.mesh-asset ""
  render.texture-asset ""
  render.sprite-v1 {json.dumps(spec)}
{extra}end

'''
scene = '''JudasScene 3
settings
  name "Setpoint replay"
  world-origin 0 0 0
  sun-direction 0.4 0.7 0.35
  sun-color 1 1 1
  ambient 0.16 0.17 0.19
  sun-enabled false
  background-color 0.047 0.071 0.082
  fidelity-policy none
  next-id 100
end

'''
scene += sprite(1,'Recorded centre',values[0]*3,0,.36,.36,'1 .65 .1',3,
                f'  scripts 1\n  script.0.id 1\n  script.0.asset "{script_id}"\n  script.0.enabled true\n  script.0.properties "{{}}"\n')
scene += sprite(2,'Tolerance',goal*3,0,.6,1.2,'.1 .65 .5',1)
scene += sprite(3,'Axis',0,0,18,.08,'.55 .65 .8',0)
for i in range(7):
    scene += sprite(4+i,'Metre',3*(i-3),0,.05,.4,'.55 .65 .8',0)
(out/'Scenes/lane.judas').write_text(scene)
with (out/'export.log').open('w') as log:
    subprocess.run([sdk/'judas_export','--native',project,out.with_name(out.name+'-game')],check=True,timeout=180,
                   stdout=log,stderr=log)

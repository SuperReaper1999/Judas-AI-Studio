"""Create an isolated game from an optional locked checkpoint and a fresh runner reset."""
import json
import subprocess
import sys
from pathlib import Path

from policy import select

sdk, out, checkpoint = [Path(arg).resolve() for arg in sys.argv[1:4]]
port = int(sys.argv[4]) if len(sys.argv)>4 else 0
if not 0 <= port <= 65535:
    raise ValueError("port")
out.mkdir()
policy = select(checkpoint)
print('Selected', policy)
reset = subprocess.run([sdk/'judas_physics_runner', '--axis-v1'], check=True,
                       input='reset 30001 2 .5 3 4 .1 .1 6 600 60\nclose\n',
                       capture_output=True, text=True, timeout=10).stdout.splitlines()[1].split()
assert reset[:2] == ['state', '0'] and reset[-1] == 'running'
count = int(sys.argv[5]) if len(sys.argv)>5 else 0
if count not in (0, 1, 32) or (port and count):
    raise ValueError("benchmark count")
x, goal = float(reset[2]), float(reset[4])
assets = out/'Assets'
assets.mkdir()
(out/'Scenes').mkdir()
project = out/'Lane.judasproj'
project.write_text('''JudasProject 1
name "Live lane"
editor-2d "true"
startup-scene "Scenes/lane.judas"
assets-dir "Assets"
scenes-dir "Scenes"
saves-dir "Saves"
''')
if len(sys.argv)>6:
    migration = json.loads(Path(sys.argv[6]).read_text())
    with project.open('a') as f:
        f.write('save-evolution '+json.dumps(json.dumps(migration))+'\n')
script_id = 'c0ba146753964c2f884862217cdead01'
(assets/'replay.js.judasmeta').write_text(f'JudasAssetMeta 1\nid "{script_id}"\ntype script\nsource ""\n')

code = Path(__file__).with_name('lane.js').read_text()
if count:
    code = code[:code.index('    start()')] + Path(__file__).with_name('bench.inc').read_text()
    code = code.replace("COUNT", str(count)).replace("DISABLED", str(checkpoint.name == 'disabled').lower())
(assets/'replay.js').write_text(code.replace('PORT', str(port)).replace('POLICY', json.dumps(policy)))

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
  name "Live lane"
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
scene += sprite(1,'Controlled body',x,0,.12,.12,'1 .65 .1',3,
                '''  body dynamic sphere
  body.half-extents 0.05 0.05 0.05
  body.radius 0.05
  body.mass 1
  body.friction 0
  body.restitution 0
  body.initial-velocity 0 0 0
  body.managed false
  body.compound-count 0
''' + f'  scripts 1\n  script.0.id 1\n  script.0.asset "{script_id}"\n  script.0.enabled true\n  script.0.properties "{{}}"\n')
scene += sprite(2,'Tolerance',goal,0,.2,.4,'.1 .65 .5',1)
scene += sprite(3,'Axis',0,0,6,.03,'.55 .65 .8',0)
for i in range(7):
    scene += sprite(4+i,'Metre',i-3,0,.02,.14,'.55 .65 .8',0)
if count == 32:
    body = scene[scene.index('  body dynamic'):scene.index('  scripts 1')]
    for i in range(1, 32):
        y = (i if i<=16 else i-32)*.112
        scene += sprite(10+i, 'Agent '+str(i), x, y, .09, .09, '1 .65 .1', 3, body)
(out/'Scenes/lane.judas').write_text(scene)
with (out/'export.log').open('w') as log:
    subprocess.run([sdk/'judas_export','--native',project,out.with_name(out.name+'-game')],check=True,timeout=180,
                   stdout=log,stderr=log)

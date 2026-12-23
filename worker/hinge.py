"""Batch independent world hinges in a source-hidden native game."""
import json
import math
import os
import random
import statistics
import subprocess as sp
import sys
from pathlib import Path

from bindings import resolve, CATALOG, fit
from lane import check, guard, digest

sdk,root=[Path(x).resolve() for x in sys.argv[1:3]]
guard(root.parent)
root.mkdir()
spec=json.loads(Path(sys.argv[3]).read_text())
sensors,ports=CATALOG['Hinge']
inputs,output=resolve(spec,sensors,ports)
teacher=[spec['teacher'][k] for k in ['tilt','angularRate']]
check(all(type(x) in (float,int) and abs(x)<=10 for x in teacher),'teacher')
script_id='abc111222333444555666777888999ff'


def sprite(n,x,y,w,h,color,extra):
    data=dict(version=1,size=[w,h],pivot=[.5,.5],rect=[0,0,1,1],tint=[1,1,1,1],
              flipX=False,flipY=False,nearest=True,pixelSnap=False,alphaPick=True,
              ySort=False,sortingLayer=n%2,order=0)
    return f'''object {n} "Rig {n}"
  position {x} {y} 0
  rotation 1 0 0 0
  scale 1 1 1
  render sprite
  render.half-extents 0.5 0.5 0.5
  render.radius 0.5
  render.color {color}
  render.alpha 1
  render.secondary-color 1 1 1
  render.secondary-alpha 1
  render.mesh-asset ""
  render.texture-asset ""
  render.sprite-v1 {json.dumps(json.dumps(data,separators=(',',':')))}
{extra}end

'''


def build(name,cases):
    source=root/name
    assets=source/'Assets'
    assets.mkdir(parents=True)
    (source/'Scenes').mkdir()
    project=source/'Hinge.judasproj'
    project.write_text('''JudasProject 1
name "Balance"
editor-2d "true"
startup-scene "Scenes/main.judas"
assets-dir "Assets"
scenes-dir "Scenes"
saves-dir "Saves"
''')
    js=Path('tasks/hinge.js').read_text()
    for key,val in [('CASES',cases),('BINDINGS',inputs),('ACTUATOR',output)]:
        js=js.replace(key,json.dumps(val,allow_nan=False))
    if name=='verify':
        # Diagnostic calls use the same compiled policy and actuator expression.
        torque=next(line.strip() for line in js.splitlines() if 'const torque=' in line)
        probe="""const w=[cases[1][1],cases[1][2]];
        for(let i=0;i<33;i++) {
            const values=[];
            for(let j=0;j<32;j++) {
                const a=i===32 ? undefined : (i-16)/4;
                const u=control(w,a,(j-16)/4);
                TORQUE
                values.push(torque);
            }
            console.log('PROBE '+JSON.stringify(values));
        }
        """
        js=js.replace('this.state={tick:0};',probe.replace('TORQUE',torque)+'this.state={tick:0};')
    (assets/'rod.js').write_text(js)
    (assets/'rod.js.judasmeta').write_text(f'JudasAssetMeta 1\nid "{script_id}"\ntype script\nsource ""\n')
    scene='''JudasScene 3
settings
  name "Hinge"
  world-origin 0 0 0
  sun-direction 0.4 0.7 0.35
  sun-color 1 1 1
  ambient 0.16 0.17 0.19
  sun-enabled false
  background-color 0.047 0.071 0.082
  fidelity-policy none
  next-id 1000
end

'''
    for i,c in enumerate(cases):
        n=2*i+1
        body='''  body dynamic box
  body.half-extents 0.06 0.5 0.06
  body.radius 0.5
  body.mass 1
  body.friction 0
  body.restitution 0
  body.initial-velocity 0 0 0
  body.managed false
  body.compound-count 0
'''
        if i==0:
            body+=f'''  scripts 1
  script.0.id 1
  script.0.asset "{script_id}"
  script.0.enabled true
  script.0.properties "{{}}"
'''
        scene+=sprite(n,3*i,.5,.12,1,'1 .65 .1' if not c[3] else '.08 .8 .6',body)
        scene+=sprite(n+1,3*i,0,.26,.12,'.7 .8 .95',f'''  joint 1
  joint.body-a {n}
  joint.body-b 0
  joint.anchor-a 0 -0.5 0
  joint.anchor-b 0 0 0
  joint.frame-a 0.70710678 0 -0.70710678 0
  joint.frame-b 0.70710678 0 -0.70710678 0
  joint.enabled true
  joint.limits false
  joint.motor false
  joint.spring false
  joint.lower -1
  joint.upper 1
  joint.speed 0
  joint.max-force 0
  joint.rest 0
  joint.stiffness 0
  joint.damping 0
''')
    (source/'Scenes/main.judas').write_text(scene)
    game=root/(name+'-game')
    sp.run([sdk/'judas_export','--native',project,game],check=True,timeout=150)
    return game

def run(name,cases,api='opengl'):
    game=build(name,cases)
    route=game/'route'
    route.write_text('FRAMES 181\nFRAME_SECONDS 0.016666667\nENTITY 1\nSCREENSHOT 14 kick.png\nSCREENSHOT 57 fall.png\nSCREENSHOT 178 end.png\n')
    env=dict(os.environ,SDL_AUDIODRIVER='dummy',JUDAS_GRAPHICS=api,JUDAS_TEST_SCRIPT=str(route),
             XDG_CONFIG_HOME=str(root/'config'),XDG_DATA_HOME=str(root/'data'),XDG_STATE_HOME=str(root/'state'))
    with (game/'log').open('w') as log:
        sp.run(['stdbuf','-oL',game/'judas'],cwd=game,env=env,stdout=log,stderr=log,timeout=120,check=True)
    rows=[[] for _ in cases]
    for line in (game/'log').read_text().splitlines():
        if line.startswith('JS: ROD '):
            r=json.loads(line[8:])
            check(r[1]==len(rows[r[0]]) and r[8]==1 and all(map(math.isfinite,r)), 'state')
            rows[r[0]].append(r)
    check(all(len(r)==180 for r in rows),'incomplete')
    return rows


def kick(seed):
    rng=random.Random(seed)
    return rng.choice([-1,1])*rng.uniform(1,4)


def metrics(rows):
    return dict(angle=statistics.mean(abs(r[5]) for trial in rows for r in trial),
                pivot=max(r[7] for trial in rows for r in trial),
                violations=sum(max(abs(r[5]) for r in trial)>.7 for trial in rows))


def paired(name,seeds,w,api):
    rows=run(name,[[kick(s),*pair,i] for s in seeds for i,pair in enumerate([teacher,w])],api)
    for trial in rows[1::2]:
        check(max(abs(math.tanh(w[0]*r[2]+w[1]*r[3])-r[4]) for r in trial)<=1e-5,'export mismatch')
    result={'authored':metrics(rows[::2]),'clone':metrics(rows[1::2])}
    print(name,result,flush=True)
    check(max(v['pivot'] for v in result.values())<.02,'pivot drift')
    return result


if sys.argv[4]=='smoke':
    rows=run('support',[[kick(s),*pair,0] for s in range(51000,51002) for pair in ([0,0],teacher)])
    print(metrics(rows[::2]),metrics(rows[1::2]))

    check(metrics(rows[::2])['violations']==2 and metrics(rows[1::2])['violations']==0,'support')
elif sys.argv[4]=='fit':
    demos=run('teacher',[[kick(s),*teacher,0] for s in range(50100,50116)])
    w=fit(demos)
    locked=dict(spec=spec,weights=w,demonstrations=metrics(demos),sdk=digest(sdk/'SDK_MANIFEST.json'),
                template=digest(Path('tasks/hinge.js')))
    (root/'locked.json').write_text(json.dumps(locked,indent=2))
    print('locked',w,flush=True)
    valid=paired('validation',range(51000,51016),w,'vulkan')
    (root/'validation.json').write_text(json.dumps(valid,indent=2))
elif sys.argv[4] in ('test','play','verify'):
    path=Path(sys.argv[5])
    check(digest(path)==sys.argv[6],'checkpoint digest')
    locked=json.loads(path.read_text())
    check(locked['spec']==spec and locked['template']==digest(Path('tasks/hinge.js'))
          and locked['sdk']==digest(sdk/'SDK_MANIFEST.json'),'stale artifact')
    w=locked['weights']
    check(len(w)==2 and all(type(v) in (int,float) and abs(v)<50 for v in w),'gains')
    if sys.argv[4]=='verify':
        paired('verify',[53001],w,'vulkan')
        lines=(root/'verify-game/log').read_text().splitlines()
        probes=[json.loads(s[10:]) for s in lines if s.startswith('JS: PROBE ')]
        check(len(probes)==33 and all(len(r)==32 for r in probes),'incomplete grid')
        check(probes[-1]==[0]*32,'missing input torque')
        def deviation(pair):
            return max(abs(t/output[1]-math.tanh(pair[0]*(i-16)/4+pair[1]*(j-16)/4))
                       for i,row in enumerate(probes[:32]) for j,t in enumerate(row))
        actual=deviation(w)
        wrong=deviation([w[0],-w[1]])
        check(actual<=1e-5 and wrong>1e-5,'conformance gate')
        print('maximum normalized error',actual,'rejected reversed damping',wrong)
    elif sys.argv[4]=='play':
        paired('play',[53001],w,'opengl')
    else:
        result=paired('test',range(52000,52100),w,'opengl')
        (root/'test.json').write_text(json.dumps(result,indent=2))
else:
    raise ValueError('unknown stage')

"""Verify the pinned clone or explicitly selected Studio checkpoint in a fresh ordinary P4 game fixture."""
import hashlib
import json
import math
import os
import re
import job
import tasks
from pathlib import Path
import shutil
import subprocess
import sys

from lane import check, digest, guard

sdk, base, run, out = [Path(x).resolve() for x in sys.argv[1:5]]
guard(out.parent)
out.mkdir()
task=None
reverse=False
if len(sys.argv)==6:
    path=run/'checkpoint.json'
    check(path.stat().st_size<=job.CAP and digest(path)==sys.argv[5],'unapproved checkpoint')
    envelope=json.loads(path.read_text())
    data=envelope['data']
    check(job.checksum(data)==envelope['sha256'] and len(data['records'])==13,'invalid session')
    result=json.loads((run/'result.json').read_text())
    index=min(range(13),key=lambda i:(data['records'][i]['exits'],-data['records'][i]['score']))
    check(index==result['best'] and result['candidate']==data['records'][index],'selection changed')
    w=result['candidate']['w']
    reverse,wide,effort,_,_=data['identity'][-5]
    task=tasks.load(tasks.bindings())['reverse' if reverse else 'lane']
    if wide:
        task.update(range=3,separation=1,boundary=5 if reverse else 4)
    task['weights'][2]=.1 if effort else .01
    check(result['task']==task,'incompatible bindings')
    requested='session-v1'
else:
    lock=run/'locked.json'
    # Two independently replayed checkpoints. Verify the exact bytes we consume.
    with lock.open('rb') as stream:
        raw = stream.read(8193)
    sha = hashlib.sha256(raw).hexdigest()
    if sha == '0f9e488dd448eece1ed197a4009466cdf39c370e0f3cf06231069e2004331a0e':
        check(digest(sdk/'SDK_MANIFEST.json') ==
              '6747be755c29352fa8363a45f1250aaf0d7728f65753bd6fc3b84b899fd33ffb',
              'this clone requires the reviewed Judas 2.6 SDK')
        requested = 'clone-sdk26-v1'
    else:
        check(sha == 'e5cbec37ee53c6a8817bfa57c9fab6bb0f0defe7ba9908ddcf6a44715eb578ca',
              'unknown checkpoint')
        requested = 'clone-v1'
    w = json.loads(raw)['lane']['clone']
check(len(w)==2 and all(type(v) in (int,float) and math.isfinite(v) and abs(v)<16 for v in w),'bounds')
source=out/'project'
for path in ('Lane.judasproj','Scenes/lane.judas','Assets/replay.js.judasmeta'):
    (source/path).parent.mkdir(exist_ok=True,parents=True)
    shutil.copyfile(base/path,source/path)
script=Path('game/lane.js').read_text().replace('PORT','0').replace('POLICY',json.dumps(w+[requested]))
if task:
    from lane import Runner
    runner=Runner(sdk/'judas_physics_runner')
    try:
        cfg=' '.join(str(task[k]) for k in ('range','separation','boundary','acceleration'))
        state=tasks.observe(runner.ask(f'reset 32001 {cfg} 0 0 6 360 360'))
    finally:
        runner.close()
    scene=source/'Scenes/lane.judas'
    coords=iter([state[1],state[3]])
    scene.write_text(re.sub(r'  position [^ ]+ ',lambda _:f'  position {next(coords)} ',scene.read_text(),count=2))
    if reverse:
        gap=state[3]-state[1]
        target=math.copysign(.5+.5*abs(gap)/(2*task['range']),gap)
        script=script.replace('const error=entity("2").transform.position.x-x;',
            f'const error=(Math.floor((s.tick+90)/180)%2===0 ? {target} : {-target})-body.velocity.x;')
        # Two isolated sprites on a second rail show requested and actual m/s.
        text=scene.read_text()
        target_sprite=text[text.index('object 2 '):text.index('object 3 ')]
        rail=text[text.index('object 3 '):text.index('object 4 ')]
        marker=text[text.index('object 1 '):text.index('  body dynamic')]
        marker=marker.replace('object 1 "Controlled body"','object 11 "Actual speed"')+'end\n\n'
        rail=rail.replace('object 3 "Axis"','object 12 "Speed axis"').replace('position 0 0 0','position 0 1 0')
        scene.write_text(text.replace(target_sprite,target_sprite.replace('Tolerance','Requested speed'))+marker+rail)
        script=script.replace('world.setView(', f"""
        const goal=entity("2");
        const point=goal.transform;
        point.position.x=2*(Math.floor((this.state.tick+90)/180)%2===0 ? {target} : {-target});
        point.position.y=1;
        goal.transform=point;
        const speed=entity("11");
        const cursor=speed.transform;
        cursor.position.x=2*entity("1").velocity.x;
        cursor.position.y=1;
        speed.transform=cursor;
        world.setView(""").replace('height:4','height:6')
start=script.index('    return Math.max')
end=script.index('\n}',start)
script=script[:start]+"""    if(!Number.isFinite(error)||!Number.isFinite(speed)) return 0;
    return Math.tanh(policy[0]*error + policy[1]*speed);"""+script[end:]
script=script.replace('        for(let i=0;i<32;i++)',"""        console.log("INVALID "+JSON.stringify([command(null,1),command(1,undefined)]));
        for(let i=0;i<32;i++)""")
(source/'Assets/replay.js').write_text(script)
game=out/'game'
subprocess.run([sdk/'judas_export','--native',source/'Lane.judasproj',game],timeout=180,check=True)
route=out/'route'
route.write_text('FRAMES 600\nFRAME_SECONDS 0.016666667\nENTITY 1\nSCREENSHOT 70 first.png\nSCREENSHOT 155 settled.png\nSCREENSHOT 540 repeat.png\n')
env=dict(os.environ,JUDAS_GRAPHICS='vulkan' if reverse else 'opengl',JUDAS_TEST_SCRIPT=str(route),SDL_AUDIODRIVER='dummy',
         XDG_CONFIG_HOME=str(out/'config'),XDG_DATA_HOME=str(out/'data'))
with (out/'log').open('w') as f:
    subprocess.run([game/'judas'],cwd=game,env=env,timeout=60,stdout=f,stderr=f,check=True)
lines=(out/'log').read_text().splitlines()
check('JS: INVALID [0,0]' in lines,'missing sensors')
vectors=[]
for line in lines:
    if line.startswith('JS: VECTOR '):
        _,_,i,row=line.split(' ',3)
        for j,v in enumerate(json.loads(row)):
            vectors.append(((int(i)-16)/8,(j-16)/8,v))
check(len(vectors)==1024,'grid')


def compare(pair):
    errors=[abs(math.tanh(pair[0]*x+pair[1]*v)-y) for x,v,y in vectors]
    check(max(errors)<=1e-5,'divergent output')
    return max(errors)


print('grid maximum',compare(w))
try:
    compare([-w[0],w[1]])
except RuntimeError:
    print('rejected reversed feedback')
else:
    raise AssertionError('accepted divergent controller')
actions=[json.loads(line[9:]) for line in lines if line.startswith('JS: LANE ')]
check(len(actions)>=80,'action count')
if reverse:
    check(len(actions)>=200 and max(abs(a[1]) for a in actions)<task['boundary'],'boundary')
    for t in (75,210,390,570):
        sample=next(a for a in actions if a[0]==t)
        goal=target if ((t+90)//180)%2==0 else -target
        check(abs(sample[2]-goal)<.05,'speed reversal')
else:
    check(actions[-1][6]>=30,'hold')
for tick,x,v,error,u,dt,held,name in actions:
    check(name==requested and abs(math.tanh(w[0]*error+w[1]*v)-u)<1e-5,'live action')
print('live actions',len(actions),'held',actions[-1][6])

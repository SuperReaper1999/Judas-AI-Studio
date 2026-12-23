"""Studio P6.1. Black-box stock Recovery Lab through the packaged player."""
import argparse, gzip, hashlib, json, math, os, random, re, shutil, subprocess, sys, time
from pathlib import Path
from statistics import mean

ROOT = Path(__file__).resolve().parents[1]
STOCK = 1.35
def digest(p):
    return hashlib.sha256(p.read_bytes()).hexdigest()

def patch(text, match, replacement):
    if text.count(match) != 1:
        raise ValueError('Unexpected Recovery Lab revision: '+match)
    return text.replace(match, replacement)

def script(original, reduction):
    if len(reduction)!=3 or any(type(i)!=int or i not in range(4) for i in reduction):
        raise ValueError('unsafe residual')
    # Keep stock guards and handover. Only adjust effort during a supported tuck.
    anchor = '  if(k>=160 && !this.transferred'
    insert = """
  const drives=r.physicalState.drives;
  let work=0,err=0,sat=0;
  for(const d of drives){
   work+=d.torque*d.torque;
   err=Math.max(err,d.angleError);
   if(d.saturated)sat++;
  }
  console.log('drive '+JSON.stringify([k,work,err,sat,drives.length]));
  if(k===76 && !this.live && !this.supine){
   const weights=REDUCTION;
   const massA=r.body('SoleA').mass,massB=r.body('SoleB').mass;
   const v=r.body('Pivot').velocity,g=physics.gravity(root);
   let total=0,x=0,y=0,z=0;
   for(const name of bones){
    const b=r.body(name),m=b.mass,c=b.transform.position;
    x+=m*(c.x-root.x);y+=m*(c.y-root.y);z+=m*(c.z-root.z);total+=m;
   }
   const speed=Math.hypot(v.x,v.y,v.z);
   const context=massA>1.6?1:massB>1.6?2:0;
   this.choice=0;
   if(total>0 && Math.abs(x/total)<.25 && speed<2 && err<.65 && g.y< -9 &&
      Math.max(massA,massB)<=3.2 && Math.min(massA,massB)>=1.34 && Math.min(massA,massB)<1.6)
    this.choice=weights[context];
   console.log('sense '+JSON.stringify([massA,massB,x/total,y/total,z/total,speed,g.y,err,this.choice]));
  }
  const reduction=this.choice??0;
  if(reduction>0 && !this.supine && !this.live){
   if(!this.trim && k>=76 && k<110 && l>0 && h>0 && l+h>3){
    this.trim=true;
    const settings=[];
    for(const j of this.regions){
     const trim=(reduction===1 && j.id==='feet') || (reduction===2 && j.id==='hip') ||
                (reduction===3 && j.id==='knees');
     settings.push(region(j.id,j.joints,j.stiffness,j.damping,j.maxTorque,trim ? .55 : j.effortWeight));
    }
    r.configurePhysical({solverDrives:true,regions:settings});
    console.log('trim '+k);
   }
   if(this.trim && !this.restored && (k>=170 || (k>=150 && left+right>1))){
    this.restored=true;
    r.configurePhysical({solverDrives:true,regions:this.regions});
    console.log('restored '+k);
   }
  }
""".replace('REDUCTION',str(reduction))
    return patch(original,anchor,insert+anchor)

def assess(log):
    def rows(key):
        prefix='JS: '+key+' '
        return [json.loads(s[len(prefix):]) for s in log.splitlines() if s.startswith(prefix)]
    pivot,rise,motor,support,drive=map(rows,['pivot','rise','motor','support','drive'])
    if len(pivot)<420 or not drive or not rise or len(rise)!=len(support):
        raise ValueError('incomplete replay: '+log[:500])
    if [p[0] for p in pivot]!=list(range(1,len(pivot)+1)):
        raise ValueError('discontinuous simulation')
    step=max(math.dist(p[1:],q[1:]) for p,q in zip(pivot,pivot[1:]))
    palms=[60*mean(p[j] for p in rise[50:65]) for j in (5,6)]
    feet=60*mean(sum(p[7:9]) for p in rise[199:220]) if len(rise)>=220 else 0
    slip=0
    for i in range(200,len(rise)):
        for side in range(2):
            if min(rise[i][7+side],rise[i-1][7+side])>.1:
                a,b=support[i][1+side],support[i-1][1+side]
                slip+=math.hypot(a['x']-b['x'],a['z']-b['z'])
    walk=motor[22][3]-motor[-1][3] if len(motor)>22 else 0
    start=motor[0][0] if motor else None
    if start and (len(drive)!=start-1 or any(d[4]!=13 for d in drive[3:])):
        raise ValueError('missing drive observations')
    ok=bool(start and len(motor)>=60 and not rows('release') and step<.06 and
            min(palms)>100 and feet>500 and walk>.6 and all(m[4] for m in motor[2:]) and
            all(p[4]>.985 and min(p[7:9])>0 for p in rise[-24:]))
    return dict(success=ok,firstMotor=start,maxStep=step,palmsN=palms,feetN=feet,
                walk=walk,slip=slip,torque2=sum(d[1] for d in drive)/60,
                maxError=max(d[2] for d in drive),saturated=sum(d[3] for d in drive),
                sense=rows('sense'),trim=rows('trim'),restore=rows('restored'),release=rows('release'),
                trajectory=hashlib.sha256(json.dumps([pivot,rise,motor,support,drive]).encode()).hexdigest())

def guard(out):
    def size(p):return sum(f.stat().st_size for f in p.rglob('*') if f.is_file())
    if size(out)>900*2**20 or size(ROOT/'out')>3900*2**20 or shutil.disk_usage(out).free < 6*2**30:
        raise RuntimeError('Storage reserve reached')
    if int(re.search(r'MemAvailable:\s+(\d+)',Path('/proc/meminfo').read_text())[1])<4*2**20:
        raise RuntimeError('Memory reserve reached')

class Trial:
    def __init__(self,engine,sdk,out):
        self.lab=engine/'tests/recovery_lab'
        self.sdk,self.out=sdk,out
        out.mkdir()
        guard(out)
        self.env=dict(os.environ,OPENBLAS_NUM_THREADS='1',SDL_AUDIODRIVER='dummy',
                      JUDAS_GRAPHICS='opengl',JUDAS_WINDOW_SIZE='480x270',
                      XDG_CACHE_HOME=str(out/'cache'),XDG_DATA_HOME=str(out/'data'),
                      XDG_CONFIG_HOME=str(out/'config'),JUDAS_TEST_SCRIPT=str(out/'route'))
        self.game=out/'lab'
        subprocess.run([sys.executable,'-B',self.lab/'generate.py',self.game],env=self.env,check=True)
        with (out/'import.json').open('w') as f:
            subprocess.run([sdk/'judas_model_import_cli','--recipe',self.game/'Imports/performer.judasimport'],
                           env=self.env,check=True,stdout=f,timeout=90)
        self.scene=self.game/'Scenes/studio.judas'
        self.js=self.game/'Assets/scripts/lab.js'
        self.base,self.original=self.scene.read_text(),self.js.read_text()
        files=[sdk/'judas',sdk/'judas_model_import_cli',sdk/'SDK_MANIFEST.json',self.lab/'generate.py',
               self.lab/'lab.js',self.lab/'pose.py',self.game/'Assets/models/performer.judasmodel',self.scene]
        (out/'identity.json').write_text(json.dumps({p.name:digest(p) for p in files},indent=2))
        self.start=time.monotonic()

    def run(self,label,mass,reduction,side='A',strength=1,dy=0,shots=False,transform=None):
        guard(self.out)
        if time.monotonic()-self.start>900:raise TimeoutError('15 minute pass limit')
        bone={'A':7,'B':13}[side]
        key=f'ragdoll.bone.{bone}.mass '
        scene=patch(self.base,key+'1.35\n',key+str(mass)+'\n')
        if not 1.34<=mass<=3.2 or not 0<strength<=1 or not 0<=dy<=.02:raise ValueError('bounds')
        if dy:scene=patch(scene,'position 0 -0.845 0','position 0 '+str(-.845+dy)+' 0')
        self.scene.write_text(scene)
        code=script(self.original,reduction)
        if transform is not None:
            code=transform(code)
        if strength!=1:
            code=patch(code,"input.held('jump') ? .5 : 1","input.held('jump') ? .5 : "+str(strength))
        self.js.write_text(code)
        route='FRAMES 452\nFRAME_SECONDS 0.016666667\n'
        if shots:
            for k in range(2,452,6):route+=f'SCREENSHOT {k} {label}-{k}.png\n'
        (self.out/'route').write_text(route)
        t=time.monotonic()
        p=subprocess.run([self.sdk/'judas',self.game/'lab.judasproj'],env=self.env,cwd=self.out,
                         stdout=subprocess.PIPE,stderr=subprocess.STDOUT,timeout=70)
        elapsed=time.monotonic()-t
        with gzip.open(self.out/(label+'.gz'),'xb') as f:f.write(p.stdout)
        p.check_returncode()
        row=dict(label=label,mass=mass,side=side,strength=strength,dy=dy,reduction=reduction,
                 seconds=elapsed,scene=digest(self.scene),script=digest(self.js),**assess(p.stdout.decode()))
        with (self.out/'episodes.jsonl').open('a') as f:f.write(json.dumps(row,allow_nan=False)+'\n')
        print(label,row['success'],round(row['torque2']),round(row['slip'],4),row['trim'],row['restore'],flush=True)
        return row

SEEDS=(43,109,211)
ZERO=[0,0,0]

def cost(row):
    if not row['success'] or row['maxError']>.75:
        return 100000
    return (row['torque2'] + 15000*row['slip'] + 80*row['saturated'] +
            500*row['maxError'] + 15*(row['firstMotor']-300))

def fit(records):
    values=[]
    for context in range(3):
        values.append([mean(cost(row) for seed,ctx,act,row in records
                            if ctx==context and a==act) for a in range(4)])
    policy=[v.index(min(v)) for v in values]
    return dict(costs=values,actions=policy)

def train(t):
    records=[]
    for seed in SEEDS:
        rng=random.Random(seed)
        for j in range(3):
            mass=rng.uniform(2.15,2.95)
            dy=rng.uniform(.0001,.0099)
            for ctx in range(3):
                for action in range(4):
                    row=t.run(f'fit-{seed}-{j}-{ctx}-{action}',mass if ctx else STOCK,
                              [action]*3,'B' if ctx==2 else 'A',dy=dy)
                    records.append((seed,ctx,action,row))
    model=fit(records)
    model['independent']=[fit([r for r in records if r[0]==seed]) for seed in SEEDS]
    for case in ['stock','heavy']:
        context=0 if case=='stock' else 1
        mass=STOCK if context==0 else 2.70
        for action in [0,1]:
            row=t.run('reference-'+case+'-'+str(action),mass,model['actions'] if action else ZERO)
            if not row['success']:raise ValueError('reference failed')
    model['schema']='studio.supported-tuck.v1'
    model['stock']=digest(t.lab/'lab.js')
    (t.out/'policy.json').write_text(json.dumps(model,indent=2)+'\n')
    print(model,flush=True)
    return model['actions']

def evaluate(t,policy):
    for i in range(100):
        dy=random.Random(20000+i).uniform(.00001,.012)
        t.run(f'nominal-{i}',STOCK,policy,dy=dy)
    for i in range(12):
        rng=random.Random(30000+i)
        m=rng.uniform(2.25,3.10)
        dy=rng.uniform(.0001,.012)
        for side in ('A','B'):
            for variant,action in enumerate([ZERO,policy]):
                t.run(f'test-{i}-{side}-{variant}',m,action,side,dy=dy)
    for i in range(4):
        for strength in (.08,.5):
            for variant,action in enumerate([ZERO,policy]):
                t.run(f'injury-{i}-{strength}-{variant}',2.3+.16*i,action,'BA'[i%2],strength)
    for variant,action in enumerate([ZERO,policy]):
        t.run(f'replay-{variant}',2.70,action,shots=True)

def main():
    a=argparse.ArgumentParser()
    a.add_argument('engine',type=Path)
    a.add_argument('sdk',type=Path)
    a.add_argument('run')
    args=a.parse_args()
    if not re.fullmatch('[a-zA-Z0-9-]+',args.run):raise ValueError('invalid run')
    t=Trial(args.engine.resolve(),args.sdk.resolve(),ROOT/'out'/args.run)
    evaluate(t,train(t))

if __name__=='__main__':main()

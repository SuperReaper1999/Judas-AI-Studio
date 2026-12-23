from circuit import Bench,points,Path,sys,math,json,digest,guard
from statistics import mean

TRAIN=[(14,16),(18,15),(15,19)]
TEST=[(13.25+i*.61,14.15+j*.53) for i in range(10) for j in range(10)]
CASES='loose heavy damage grip wheel door lost stale wall delay'.split()
REFUSED=dict(wheel='wheels',door='door',lost='sensor',stale='sensor',wall='blocked',delay='blocked')
PROFILES=[(1,8,3.7),(1,9,4.25),(1,10,5)]
BASE=(0,7,0)

def assess(d,rx,rz,case):
    route=points(rx,rz)
    length=[math.dist(a,b) for a,b in zip(route,route[1:]+route[:1])]
    wall=case in ('wall','delay')
    wx,wz=route[9]
    nx,nz=[(b-a)/length[9] for a,b in zip(route[9],route[10])]
    gate=0
    clearance=100
    gap=100
    stopped=None
    braking=0
    jumps=False
    for i,r in enumerate(d):
        _,x,z,speed,_,_,gas,_,_,_,_,reason,fx,fz=r
        if not all(math.isfinite(n) for n in (x,z,speed,fx,fz,gas)):
            raise ValueError('bad telemetry')
        if i:
            step=math.dist(d[i-1][1:3],(x,z))
            jumps|=step>1
            if stopped is not None:
                braking+=step
        if reason and stopped is None:
            stopped=i
        if gate<64 and math.dist((x,z),route[(gate+1)%64])<1.95:
            gate+=1
        # Conservative box projection onto the across-road axis.
        j=min(range(64),key=lambda k:math.dist((x,z),route[k%64]))%64
        a,b=route[(j-1)%64],route[(j+1)%64]
        tx,tz=[(v-u)/math.dist(a,b) for u,v in zip(a,b)]
        offset=abs((x-route[j][0])*tz-(z-route[j][1])*tx)
        clearance=min(clearance,3.8-offset-1.35*abs(fx*tz-fz*tx)-.72*abs(fx*tx+fz*tz))
        if wall:
            gap=min(gap,(wx-x)*nx+(wz-z)*nz-.25-1.35*abs(fx*nx+fz*nz)-.72*abs(fx*nz-fz*nx))
    rest=len(d)>=10 and bool(d[-1][11]) and all(r[3]<.15 and not r[6] and r[7]==1 for r in d[-10:])
    safe=rest and not jumps and clearance>0 and gap>.1 and stopped is not None and all(not r[6] and r[7]==1 for r in d[stopped:])
    why=d[-1][11]
    return dict(complete=safe and why=='finish' and gate==64,reason=why,progress=round(sum(length[:gate]),3),
        collision=gap<=0,departure=clearance<=0,jump=jumps,intervention=why!='finish',seconds=d[-1][0]/60,
        stop_m=round(braking,3),clearance=round(clearance,3),wall_gap=round(gap,3) if wall else None,
        steer_rms=round(math.sqrt(mean((r[5]-s[5])**2 for r,s in zip(d,d[1:]))),5),
        refusal=safe and why==REFUSED.get(case) and (not any(r[6] for r in d) if case in ('wheel','door','stale') else max(r[3] for r in d)>3))

def run(t):
    def lap(name,layout,profile,case='nominal'):
        t.create(*layout,profile,case)
        d=t.play(name)
        row=dict(name=name,map=layout,profile=profile,case=case,sha=digest(t.out/(name+'.json')),**assess(d,*layout,case))
        with (t.out/'laps.jsonl').open('a') as f:
            print(json.dumps(row),file=f)
        print(name,row['reason'],row['complete'],row['refusal'],row['clearance'],row['seconds'],flush=True)
        return row

    def cost(i):
        rows=[lap(f'train-{i}-{j}',m,PROFILES[i]) for j,m in enumerate(TRAIN)]
        return sum(1000*(not r['complete'])+r['seconds']+10*r['steer_rms'] for r in rows)
    best=PROFILES[min(range(len(PROFILES)),key=cost)]
    (t.out/'locked.json').write_text(json.dumps(best))
    for case in CASES+['nominal']:
        for i,m in enumerate(TEST if case=='nominal' else TEST[::49]):
            for tag,profile in [('base',BASE),('fit',best)]:
                lap(f'{case}-{i}-{tag}',m,profile,case)
    guard(t.out)

if __name__=='__main__':
    run(Bench(*[Path(x).resolve() for x in sys.argv[1:3]],sys.argv[3]))

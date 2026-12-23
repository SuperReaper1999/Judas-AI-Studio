"""Read application stdout or Android logcat saved from isolated cold launches."""
import sys,json,math,re
from pathlib import Path

def parse(path):
    vec,route,restore=[],{},[]
    for line in path.read_text().splitlines():
        m=re.search(r'JS: P([VTR]) (.*)',line)
        if not m:continue
        r=json.loads(m[2])
        if m[1]=='R':restore.append(r)
        if m[1]=='V':
            i,row=r
            assert i==len(vec) and len(row)==32
            for j,v in enumerate(row):
                y=1.5221409645587074*((i-16)/8)-1.083248672061169*((j-16)/8)
                assert abs(v-max(-1,min(1,y)))<1e-10
            vec.append(i)
        if m[1]=='T':
            k,x,v,e,u,mode=r
            assert k not in route and mode==('search43-v1' if k<300 else 'authored')
            raw=1.5221409645587074*e-1.083248672061169*v if k<300 else 4*e-2*v
            assert abs(u-max(-1,min(1,raw)))<1e-8
            route[k]=r[1:5]
    assert len(vec)==32
    return route,restore

def check(reference,first,reload):
    ref,_=parse(reference)
    a,events=parse(first)
    b,resume=parse(reload)
    assert not events and len(resume)==1
    tick=resume[0]['tick']
    assert 45<=tick<100 and abs(resume[0]['u']-ref[(tick-1)//3*3][3])<1e-5
    errors=[]
    for run,start in [(a,0),(b,((tick+2)//3)*3)]:
        assert list(run)==list(range(start,601,3))
        assert abs(run[297][2])<.001 and abs(run[600][2])<.001
        errors.extend(abs(v-w) for k,row in run.items() for v,w in zip(row,ref[k]))
    assert all(math.isfinite(e) and e<1e-4 for e in errors)
    print(json.dumps(dict(vectors=1024,first=len(a),restored=len(b),tick=tick,max_delta=max(errors))))
if __name__=='__main__':
    if not __debug__:raise RuntimeError('Assertions required')
    check(*map(Path,sys.argv[1:]))

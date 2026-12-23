"""Trusted editor binding authoring and explicit SDK evaluation."""
import hashlib
import json
import math
import os
from pathlib import Path
import subprocess as sp
import sys

from bindings import CATALOG, SCALES, resolve, fit
from lane import Runner, guard
from tasks import observe

ROOT=Path(__file__).resolve().parents[1]
fingerprint=hashlib.sha256(json.dumps([CATALOG,SCALES]).encode()).hexdigest()


def decode(record):
    token,*fields=record.split()
    if token!=fingerprint or len(fields)!=6 or any(not x.isdecimal() for x in fields):
        raise ValueError('stale or invalid selection')
    model,a,b,x,y,low=map(int,fields)
    if model>=len(CATALOG) or low>1 or max(x,y)>=len(SCALES):
        raise ValueError('unknown profile or scaling')
    name=list(CATALOG)[model]
    sensors,ports=CATALOG[name]
    if max(a,b)>=len(sensors):
        raise ValueError('stale input')
    keys=list(sensors)
    channels=[dict(source=keys[i],unit=sensors[keys[i]][0],scale=SCALES[g]) for i,g in ((a,x),(b,y))]
    target=next(iter(ports))
    unit,limit,_=ports[target]
    spec=dict(schema=1,inputs=channels,output=dict(target=target,unit=unit,limit=limit*(.75 if low else 1)))
    resolve(spec,sensors,ports)
    if name=='Hinge':
        spec['teacher']=json.loads((ROOT/'tasks/hinge.json').read_text())['teacher']
    return name,spec


def build(sdk,folder):
    # Only developer-owned capability tables become C literals.
    definitions=[]
    for name,(sensors,ports) in CATALOG.items():
        target=next(iter(ports))
        unit,limit,_=ports[target]
        labels=','.join(json.dumps(k+' ('+v[0]+')') for k,v in sensors.items())
        definitions.append('{"%s",%d,{%s},"%s","%s",%d}'%(name,len(sensors),labels,target,unit,limit))
    (folder/'catalog.h').write_text("""
typedef struct { const char *name; int count; const char *channels[8]; const char *output,*unit; double limit; } Catalog;
#define MODEL_COUNT %d
static const Catalog catalog[]={%s};
static const char fingerprint[]="%s";
static const double scales[]={%s};
"""%(len(definitions),','.join(definitions),fingerprint,','.join(map(str,SCALES))))
    kit=sdk/'share/judas/editor-plugin/v1/include'
    args=['cc','-std=c11','-Wall','-Wextra','-Werror','-I',kit,'-I',folder,ROOT/'plugin/bind.c']
    sp.run([*args,'-shared','-fPIC','-o',folder/'bindings.so'],check=True)
    return args


def lane(sdk,folder,spec):
    channels,output=resolve(spec,*CATALOG['Lane'])
    runner=Runner(sdk/'judas_physics_runner')
    def episode(seed,w):
        state=observe(runner.ask(f'reset {seed} 2 .5 3 {output[1]} .1 .1 6 600 60'))
        rows=[]
        while state[-1]=='running':
            t,x,v,goal=state[:4]
            values=[goal-x,v,x,goal]
            a,b=[values[i]*scale for i,scale in channels]
            u=max(-1,min(1,4*(goal-x)-2*v)) if w is None else math.tanh(a*w[0]+b*w[1])
            state=observe(runner.ask(f'step {t} {u}'))
            rows.append([seed,t,a,b,u])
        return state[-1],rows
    try:
        w=fit([episode(seed,None)[1] for seed in range(50100,50116)])
        result=dict(weights=w,validation=[episode(s,w)[0] for s in range(51000,51016)])
        (folder/'lane.json').write_text(json.dumps(result,indent=2))
        print(result)
    finally:
        runner.close()


def materialize(sdk,folder,train):
    path=folder/'selection'
    if path.is_symlink() or path.stat().st_size>128:
        raise ValueError('invalid selection file')
    name,spec=decode(path.read_text())
    dest=folder/'task.json'
    dest.write_text(json.dumps(spec,indent=2))
    print('Saved',dest,flush=True)
    if train:
        if name=='Lane':
            lane(sdk,folder,spec)
        elif name=='Hinge':
            sp.run([sys.executable,'-B','worker/hinge.py',sdk,folder/'fit',dest,'fit'],
                   cwd=ROOT,check=True,timeout=420)


if __name__=='__main__':
    import argparse
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('sdk',type=Path)
    parser.add_argument('name')
    parser.add_argument('--fit',action='store_true',help='fit after Save bindings and closing the editor')
    args=parser.parse_args()
    if not args.name.isascii() or not args.name.replace('-','').isalnum() or len(args.name)>40:
        parser.error('use a fresh alphanumeric run name')
    sdk=args.sdk.resolve()
    folder=ROOT/'out'/args.name
    guard(folder.parent)
    folder.mkdir(mode=0o700)
    build(sdk,folder)
    env={k:v for k,v in os.environ.items() if not k.startswith('JUDAS_EDITOR_')}
    env.update(STUDIO_BINDINGS_DIR=str(folder),JUDAS_EDITOR_PLUGIN=str(folder/'bindings.so'))
    sp.run([sdk/'judas_editor',sdk/'projects/ai_workshop/AI_Workshop.judasproj'],env=env,check=True)
    if (folder/'selection').exists():
        materialize(sdk,folder,args.fit)

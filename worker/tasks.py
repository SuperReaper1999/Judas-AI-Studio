"""Typed axis-v1 bindings and deterministic reward preview for the CPU pilot."""
import json
import math
from pathlib import Path

from lane import check


def load(spec):
    check(spec['format']==1 and spec['runner']=='axis-v1', 'stale runner')
    check(spec['channels']==[['position','m'],['velocity','m/s'],['goal','m']]
          and spec['action']==['acceleration','normalized'], 'channel or unit')
    for task in spec['tasks'].values():
        unit={'position':'m','velocity':'m/s'}.get(task['objective'])
        check(unit and task['features']==['error:'+unit,'velocity:m/s'], 'feature or unit')
        r=task['range']
        check(0<r<=100 and 0<task['separation']<2*r and r<=task['boundary']<=1000
              and 0<task['acceleration']<=100, 'physics bounds')
        check(len(task['weights'])==3 and all(0<=v<=10 for v in task['weights']), 'reward')
    return spec['tasks']


def observe(reply):
    fields=reply.split()
    check(len(fields)==8 and fields[0]=='state',reply)
    tick,x,v,g,u,hold=map(float,fields[1:7])
    check(all(map(math.isfinite,[tick,x,v,g,u,hold])) and fields[7] in
          ('running','timeout','boundary','settled'), 'invalid state')
    return [int(tick),x,v,g,u,fields[7]]


def reward(task,target,state,u):
    speed=state[2]
    err=abs(target-state[1 if task['objective']=='position' else 2])
    terms=[w*x for w,x in zip(task['weights'],[err,abs(speed),u*u])]
    return err,terms


def clamp(value):
    check(math.isfinite(value),'nonfinite')
    return max(-1,min(1,value))


def episode(runner,task,seed,weights=None,rng=None):
    cfg=' '.join(str(task[k]) for k in ('range','separation','boundary','acceleration'))
    state=observe(runner.ask(f'reset {seed} {cfg} 0 0 6 360 360'))
    gap=state[3]-state[1]
    desired=math.copysign(.5+.5*abs(gap)/(2*task['range']),gap)
    pos=task['objective']=='position'
    rows=[]
    for i in range(60):
        target=state[3] if pos else (desired if i<30 else -desired)
        features=[target-state[1 if pos else 2],state[2]]
        a,b=features
        noise=rng.gauss(0,.2) if rng else 0
        mean=math.tanh(weights[0]*a+weights[1]*b) if weights is not None else clamp(4*a-2*b if pos else 2*a)
        u=clamp(mean+noise)
        after=observe(runner.ask(f'step {state[0]} {u}'))
        check(state[0]==6*i and 0<after[0]-state[0]<=6 and abs(after[4]-u)<1e-6,'alignment')
        err,terms=reward(task,target,after,u)
        cost=sum(terms)+(10*(60-i) if after[-1]=='boundary' else 0)
        rows.append(dict(before=state,target=target,features=features,mean=mean,noise=noise,
                         action=u,after=after,error=err,terms=terms,reward=-cost))
        state=after
        if state[-1]!='running':
            break
    check(state[-1] in ('boundary','timeout'),'terminal')
    return dict(seed=seed,rows=rows,error=(sum(r['error'] for r in rows)+10*(60-len(rows)))/60,
                score=sum(r['reward'] for r in rows)/60,reason=state[-1])


def bindings():
    return json.loads(Path('tasks/axis.json').read_text())


if __name__=='__main__':
    for name,task in load(bindings()).items():
        print(name, 'preview',reward(task,1,[6,.25,.5,1,.25,'running'],.25))
    for change in ('runner','channels','unit','weights'):
        data=bindings()
        if change=='runner':
            data['runner']='axis-v0'
        elif change=='channels':
            data['channels'][1][0]='spin'
        elif change=='unit':
            data['tasks']['reverse']['features'][0]='error:m'
        else:
            data['tasks']['wide']['weights'][1]=float('nan')
        try:
            load(data)
        except RuntimeError:
            continue
        raise AssertionError(change)
    print('PASS invalid contract controls')

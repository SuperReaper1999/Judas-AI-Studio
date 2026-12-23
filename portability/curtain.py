"""A sliding stage curtain must stop at three different cues and hold still."""
import json,sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'worker'))
from lane import Runner,check
from tasks import load,observe,reward,clamp

def run(r,task,seed,control):
    cfg=' '.join(str(task[k]) for k in ('range','separation','boundary','acceleration'))
    state=observe(r.ask(f'reset {seed} {cfg} 0 0 6 720 720'))
    hits=0
    cost=0
    for cue in task['cues']:
        settled=0
        for i in range(40):
            u=clamp(5*(cue-state[1])-2*state[2]) if control else 0
            state=observe(r.ask(f'step {state[0]} {u}'))
            err,terms=reward(task,cue,state,u)
            cost+=sum(terms)
            settled=settled+1 if err<.035 and abs(state[2])<.05 else 0
        hits+=int(settled>=4)
    check(state[0]==720 and state[-1]=='timeout','incomplete trial')
    return hits,cost

if __name__=='__main__':
    spec=json.loads(Path(__file__).with_name('curtain.json').read_text())
    task=load(spec)['stage']
    r=Runner(Path(sys.argv[1])/'judas_physics_runner')
    try:
        for control in (False,True):
            rows=[run(r,task,i,control) for i in range(801,821)]
            check(rows[0]==run(r,task,801,control),'reset changed')
            print(json.dumps(dict(control=control,hits=sum(x for x,_ in rows),cost=sum(y for _,y in rows),trials=rows)))
            if control:check(all(h==3 for h,_ in rows),'missed cue')
    finally:r.close()

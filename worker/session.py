"""Bounded Studio task sessions using the existing supervised job protocol."""
import json
import math
import os
import random
import statistics
import sys
from pathlib import Path

sys.path.insert(0,str(Path(__file__).resolve().parent))
import job
import lane
import tasks

ROOT=Path(__file__).resolve().parents[1]
BATCHES=12
# Each checkpoint is a complete update followed by frozen-policy evaluation.
job.TOTAL=BATCHES+1


def settings(path):
    if path.is_symlink() or path.stat().st_size>64:
        raise job.Invalid()
    parts=path.read_text().split()
    if len(parts)!=5 or any(v not in ('0','1') for v in parts):
        raise job.Invalid()
    return list(map(int,parts))


def gradient(episodes,w):
    # On-policy REINFORCE, with exploration before the action clamp.
    returns=[]
    for e in episodes:
        g=0
        values=[]
        for r in reversed(e['rows']):
            g=r['reward']+.96*g
            values.append(g)
        returns.append(values[::-1])
    grad=[0.,0.]
    for i,e in enumerate(episodes):
        for t,r in enumerate(e['rows']):
            base=sum(v[t] if t<len(v) else 0 for k,v in enumerate(returns) if k!=i)/(len(episodes)-1)
            advantage=returns[i][t]-base
            for k in range(2):
                grad[k]+=advantage*r['noise']/.04*(1-r['mean']**2)*r['features'][k]
    scale=.025/max(60*len(episodes),math.hypot(*grad))
    return [a+scale*b for a,b in zip(w,grad)]


def measure(runner,task,w,seeds):
    trials=[tasks.episode(runner,task,s,w) for s in seeds]
    return dict(error=statistics.mean(t['error'] for t in trials),
                exits=sum(t['reason']=='boundary' for t in trials),
                score=statistics.mean(t['score'] for t in trials))


class Studio(job.Session):
    def run(self):
        cmd=os.read(0,128)
        if cmd not in (b'v1 start',b'v1 restore'):
            raise job.Invalid()
        lane.guard(self.root.parent)
        spec=ROOT/'tasks/axis.json'
        lock=ROOT/'evidence/p5/locked.json'
        config=settings(self.root/'settings')
        reverse,wide,effort,curriculum,scratch=config
        parent=self.root/'parent.json'
        inherited=None
        if parent.exists():
            if parent.is_symlink() or parent.stat().st_size>2048:
                raise job.Invalid()
            inherited=json.loads(parent.read_text())
            if inherited['reverse']!=reverse or scratch or len(inherited['w'])!=2 or not all(
                    type(v) in (int,float) and math.isfinite(v) and abs(v)<16 for v in inherited['w']):
                raise job.Invalid()
        self.identity.append(inherited)
        self.identity.extend([config,*[lane.digest(p) for p in (spec,lock,Path(__file__),Path(tasks.__file__))]])
        if cmd==b'v1 restore':
            self.load()
        elif self.path.exists():
            raise job.Invalid()
        name='reverse' if reverse else 'lane'
        task=tasks.load(json.loads(spec.read_text()))[name]
        task['weights'][2]=.1 if effort else .01
        if wide:
            task.update(range=3,separation=1,boundary=5 if reverse else 4)
        initial=[0.,0.] if scratch else json.loads(lock.read_text())[name]['clone']
        if inherited:
            initial=inherited["w"]
        runner=lane.Runner(self.runner_path)
        try:
            while len(self.records)<job.TOTAL:
                i=len(self.records)
                stage=dict(task)
                if curriculum and i<=6:
                    stage.update(range=1,separation=.4)
                w=self.records[-1]['w'] if i else initial
                if i:
                    rng=random.Random((8100 if inherited else 7100)+i)
                    batch=[tasks.episode(runner,stage,(400 if inherited else 200)+8*i+s,w,rng) for s in range(8)]
                    w=gradient(batch,w)
                if not all(math.isfinite(v) and abs(v)<16 for v in w):
                    raise job.Invalid()
                result=measure(runner,task,w,range(10010,10026))
                self.records.append(dict(w=w,stage=stage['range'],**result))
                self.index=len(self.records)
                self.metric=result['error']
                self.save()
                job.atomic_write(self.root/'scores', ''.join(
                    f"{r['error']:.6f} {r['exits']} {r['score']:.6f}\n"
                    for r in self.records).encode())
                if self.index<job.TOTAL:
                    self.send('progress')
                    self.boundary()
            self.index=job.TOTAL
            # Never choose on test scores. Keep authored as a separate comparator.
            best=min(range(self.index),key=lambda k:(self.records[k]['exits'],-self.records[k]['score']))
            self.metric=self.records[best]['error']
            job.atomic_write(self.root/'result.json',job.encode(dict(task=task,parent=inherited,best=best,
                candidate=self.records[best],authored=measure(runner,task,None,range(10010,10026)))))
        finally:
            runner.close()


if __name__=='__main__':
    # Private worker process. Preserve the P3 file digest used by its checkpoint identity.
    job.Session=Studio
    job.main(Path(sys.argv[1]),Path(sys.argv[2]))

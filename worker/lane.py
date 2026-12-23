"""One serial, CPU-only bounded policy search using the public SDK."""
import hashlib
import json
import math
from pathlib import Path
import random
import resource
import shutil
import signal
import statistics as stats
import subprocess
import sys
import time
import zlib

clock = time.perf_counter
CONFIG = '2 .5 3 4 .1 .1 6 600 60'


def check(ok, message):
    if not ok:
        raise RuntimeError(message)


def digest(path):
    with path.open('rb') as f:
        return hashlib.file_digest(f, 'sha256').hexdigest()


def guard(out):
    avail = int(Path('/proc/meminfo').read_text().split('MemAvailable:')[1].split()[0])
    check(avail >= 4*1024**2, 'reserve 4 GiB for host')
    check(shutil.disk_usage(out).free >= 6*1024**3, 'reserve disk')
    check(sum(f.stat().st_size for f in out.rglob('*') if f.is_file()) < 3*1024**3, 'Studio quota')


class Runner:
    def __init__(self, exe):
        self.p = subprocess.Popen([exe, '--axis-v1'], stdin=subprocess.PIPE, stdout=subprocess.PIPE,
                                  text=True, bufsize=1)
        self.resets = []
        self.steps = 0
        self.loop = 0.
        check(self.p.stdout.readline() == 'axis-v1 120\n', 'protocol')

    def ask(self, request):
        self.p.stdin.write(request + '\n')
        return self.p.stdout.readline().strip()

    def close(self):
        check(self.ask('close') == 'closed' and self.p.wait(timeout=3) == 0, 'close')

    def episode(self, seed, gains, trace):
        start = clock()
        response = self.ask(f'reset {seed} {CONFIG}')
        loop = clock()
        self.resets.append(loop-start)
        score = effort = overshoot = 0.
        previous = None
        actions = []
        while True:
            kind, tick, x, speed, goal, applied, stable, reason = response.split()
            t = int(tick)
            pos, velocity, target, u = map(float, (x, speed, goal, applied))
            check(kind == 'state' and all(map(math.isfinite, (pos, velocity, target, u))), response)
            error = target-pos
            if previous is None:
                check(t == 0 and abs(error) >= .499999 and max(abs(target), abs(pos)) <= 2, 'reset')
                direction = math.copysign(1, error)
                trace.append(response)
            else:
                dt = t-previous
                check(1 <= dt <= 6 and t <= 600 and abs(u-max(-1,min(1,command))) < 1e-6, response)
                score += last_error-abs(error) - (.01*u*u+.005)*dt/6
                effort += u*u*dt/120
                overshoot = max(overshoot, -direction*error)
                trace.append([command, response])
            if reason != 'running':
                break
            command = gains[0]*error - gains[1]*velocity
            check(math.isfinite(command), 'nonfinite control')
            last_error, previous = abs(error), t
            response = self.ask(f'step {t} {command}')
        check(reason in ('settled','timeout','boundary'), reason)
        check(reason != 'settled' or int(stable) == 60, 'hold')
        score += {'settled':2, 'boundary':-2, 'timeout':0}[reason]
        self.steps += t
        self.loop += clock()-loop
        return dict(seed=seed, score=score, effort=effort, overshoot=overshoot, ticks=t, reason=reason)


def summary(rows):
    times = [r['ticks']/120 for r in rows if r['reason']=='settled']
    return dict(success=len(times), boundary=sum(r['reason']=='boundary' for r in rows),
                mean_seconds=stats.mean(times) if times else None,
                fastest=min(times, default=None), slowest=max(times, default=None),
                **{k:stats.mean(r[k] for r in rows) for k in ('effort','overshoot','score')})


def population(evaluate, root):
    seeds = random.Random(42).sample(range(2000),240)
    policies = {'zero':(0,0), 'authored':(4,2)}
    for run in range(3):
        rng = random.Random(42+run)
        pop = [(2**rng.uniform(-1,4),2**rng.uniform(-2,2)) for _ in range(8)]
        for generation in range(8):
            selected = [seeds.pop() for _ in range(10)]
            def rank(g):
                rows = evaluate(f'train-{run}-{generation}',g,selected)
                return stats.mean(r['score'] for r in rows)
            elite = sorted(pop,key=rank,reverse=True)[:2]
            scale = .65*(.8**generation)
            pop = elite + [tuple(max(.05,min(limit,v*math.exp(rng.gauss(0,scale))))
                                 for v,limit in zip(elite[i%2],(16,5))) for i in range(6)]
        policies[f'search{42+run}'] = elite[0]
        guard(root)
    return policies


def select(evaluate, policies):
    validation = {k:summary(evaluate('validation',g,range(10000,10050)))
                  for k,g in policies.items() if k.startswith('search')}
    winner = max(validation,key=lambda k:validation[k]['score'])
    lock = dict(validation=validation, policies=policies, winner=winner)
    return lock


def main(sdk, out):
    check(out.parent == Path('out').resolve(), 'use a fresh immediate child of out')
    guard(out.parent)
    out.mkdir()
    subprocess.run([sys.executable,'-B',sdk/'tools/package_sdk.py','verify',sdk], check=True)
    exe = sdk/'judas_physics_runner'
    signal.alarm(900)
    resource.setrlimit(resource.RLIMIT_AS, (1500*1024**2, 1500*1024**2))
    runner = Runner(exe)
    info = {str(p.name):digest(p) for p in (exe, sdk/'SDK_MANIFEST.json', Path(__file__), Path('docs/P2.md'))}
    check(runner.ask('reset 42 '+CONFIG).startswith('state 0 '), 'debug')
    for cmd, code in [('step 0 nan','action'),('step 1 0','tick'),('reset -1 '+CONFIG,'settings')]:
        check(runner.ask(cmd) == 'error '+code, cmd)
    check(runner.ask('step 0 0').startswith('state 6 '), 'invalid input advanced')
    trace = []
    check(runner.episode(42,(0,-0.),trace)['reason']=='timeout', 'zero')
    check(runner.ask('reset 42 '+CONFIG).startswith('state 0 '), 'reset')
    for t in range(0,600,6):
        if runner.ask(f'step {t} 1').endswith(' boundary'):
            break
    else:
        raise RuntimeError('constant action should exit')

    stream = (out/'episodes.z').open('xb')
    compressor = zlib.compressobj(1)
    def evaluate(tag, gains, seeds):
        rows = []
        for seed in seeds:
            trace = []
            row = runner.episode(seed, gains, trace)
            stream.write(compressor.compress((json.dumps([tag,gains,row,trace])+'\n').encode()))
            check(stream.tell() < 256*1024**2, 'trace cap')
            rows.append(row)
        return rows

    start = clock()
    ticks = runner.steps
    policies = population(evaluate, out.parent)
    elapsed = clock()-start
    info.update(train_seconds=elapsed, train_ticks=runner.steps-ticks, episodes=1920)
    lock = select(evaluate, policies)
    winner = lock['winner']
    (out/'locked.json').write_text(json.dumps(lock,indent=2))
    scores = {}
    for name,g in policies.items():
        rows = evaluate(name,g,range(20000,20100))
        scores[name] = summary(rows)
        if name == winner:
            worst = min(rows,key=lambda r:r['score'])
    stream.write(compressor.flush())
    stream.close()
    traces = []
    for _ in range(2):
        traces.append([])
        check(runner.episode(worst['seed'],policies[winner],traces[-1]) == worst, 'score divergence')
    resets = sorted(runner.resets)
    info.update(loop_ticks_per_s=runner.steps/runner.loop, reset_p50_us=stats.median(resets)*1e6,
                reset_p95_us=resets[int(.95*len(resets))]*1e6)
    runner.close()
    cold = Runner(exe)
    traces.append([])
    cold.episode(worst['seed'],policies[winner],traces[-1])
    cold.close()
    check(traces[0] == traces[1] == traces[2], 'replay diverged')
    (out/'worst.json').write_text(json.dumps(traces[0],indent=2))
    info.update(worst=worst, scores=scores, **lock, invalid_actions=0,
                rss_kib=resource.getrusage(resource.RUSAGE_SELF).ru_maxrss,
                children_peak_kib=resource.getrusage(resource.RUSAGE_CHILDREN).ru_maxrss)
    (out/'report.json').write_text(json.dumps(info,indent=2)+'\n')
    print(winner,scores[winner])
    check(scores[winner]['success'] >= 90, 'held-out gate')


if __name__ == '__main__':
    main(*[Path(arg).resolve() for arg in sys.argv[1:]])

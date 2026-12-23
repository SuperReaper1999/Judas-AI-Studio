"""Check the real player logs and the build-time policy boundary."""
import json
import sys
from pathlib import Path
from tempfile import TemporaryDirectory

from policy import select

lock = json.loads(Path('evidence/p2/locked.json').read_text())
with TemporaryDirectory() as tmp:
    path = Path(tmp)/'policy.json'
    fallback = [4, 2, 'authored']
    assert select(path) == fallback
    for invalid in ['{', 'null', json.dumps(dict(lock, version=2)),
                    json.dumps(dict(lock, policies={'search43':[99, 0]}))]:
        path.write_text(invalid)
        assert select(path) == fallback

root = Path(sys.argv[1])
kp, kd = lock['policies'][lock['winner']]


def expected(error, speed):
    return min(1, max(-1, kp*error - kd*speed))


def rows(log, key):
    prefix = 'JS: '+key+' '
    return [line[len(prefix):] for line in log.splitlines() if line.startswith(prefix)]


def trace(log):
    return [json.loads(line) for line in rows(log, 'LANE')]


normal = (root/'run.log').read_text()
cold = (root/'cold.log').read_text()
errors = []
for log in (normal, cold):
    vectors = rows(log, 'VECTOR')
    assert len(vectors) == 32
    for i, vector in enumerate(vectors):
        index, values = vector.split(' ', 1)
        values = json.loads(values)
        assert int(index) == i and len(values) == 32
        for j, value in enumerate(values):
            errors.append(abs(value - expected((i-16)/8, (j-16)/8)))
    for tick, x, v, error, action, dt, held, name in trace(log):
        assert name == 'search43-v1' and abs(error+x-.499915004) < 1e-6
        errors.append(abs(action-expected(error, v)))
    assert trace(log)[-1][6] >= 30
assert all(e <= 1e-5 for e in errors)
resume, = rows(cold, 'RESUME')
assert json.loads(resume)['tick'] == 27
control = trace(normal)
assert [r[0] for r in control] == list(range(0, 240, 3))
continued = trace(cold.split('JS: RESUME ')[1])
assert len(continued) >= 71 and continued[:71] == control[9:]
print('1024 vectors per launch, max error', max(errors), '71 identical resumed decisions')

baseline = trace((root.parent/'play-authored/run.log').read_text())
assert baseline[0][:4] == control[0][:4] and baseline[-1][6] >= 30
assert baseline[1][4] != control[1][4]
for tick, x, v, error, action, dt, held, name in baseline:
    assert name == 'authored' and abs(action-min(1, max(-1, 4*error-2*v))) <= 1e-5
for group in (control, baseline):
    print(group[0][-1], 'first sampled 0.5s hold at tick', next(r[0] for r in group if r[6]>=30))

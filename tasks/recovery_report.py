"""Recompute paired results, optionally checking the original player output."""
import gzip
import json
import sys
from pathlib import Path
from statistics import mean
from recovery import ZERO, assess, fit


def report(root):
    rows = [json.loads(l) for l in (root/'episodes.jsonl').read_text().splitlines()]
    by = {r['label']:r for r in rows}
    assert len(by)==len(rows)==278
    model = json.loads((root/'policy.json').read_text())
    training = []
    for name,row in by.items():
        if name.startswith('fit-'):
            seed,_,context,action=map(int,name.split('-')[1:])
            training.append((seed,context,action,row))
    assert len(training)==108
    for k,v in fit(training).items():
        assert v==model[k]
    assert model['actions']==[1,2,2]
    nominal=[by[f'nominal-{i}'] for i in range(100)]
    assert len({r['scene'] for r in nominal})==100
    assert not {r['scene'] for r in rows[:108]} & {r['scene'] for r in rows[108:]}
    for i in range(2):
        assert by[f'replay-{i}']['trajectory']==by[f'reference-heavy-{i}']['trajectory']
    result=dict(nominal=sum(r['success'] for r in nominal),
                worstPivotStep=max(r['maxStep'] for r in rows[108:]),
                seconds=sum(r['seconds'] for r in rows))
    for prefix in ('reference-stock','reference-heavy','test','injury'):
        pairs=[(r,by[k[:-1]+'1']) for k,r in by.items() if k.startswith(prefix) and k.endswith('-0')]
        assert len(pairs)=={'test':24,'injury':8}.get(prefix,1)
        for a,b in pairs:
            assert a['scene']==b['scene'] and a['strength']==b['strength']
            assert a['reduction']==ZERO and b['reduction']==model['actions']
            if b['success']:
                assert b['trim']==[76] and b['restore']==[150]
        def metrics(group):
            return dict(success=sum(r['success'] for r in group),
                        release=sum(bool(r['release']) for r in group),
                        **{k:mean(r[k] for r in group) for k in
                           ('slip','torque2','maxError','saturated','walk')})
        a,b=map(metrics,zip(*pairs))
        result[prefix]=dict(authored=a,learned=b,
                            lost=[r['label'] for r,s in pairs if r['success'] and not s['success']],
                            lower=sum(r['torque2']>s['torque2'] for r,s in pairs),
                            reductionPct=100*(1-b['torque2']/a['torque2']))
    # Recovery and passive release have different durations.
    result['injury'].pop('reductionPct')
    assert result['nominal']>=95 and result['worstPivotStep']<.06
    assert result['test']['lower']==24 and not result['injury']['lost']
    assert result['test']['learned']['success']==result['test']['authored']['success']==24
    return result


if __name__=='__main__':
    root=Path(sys.argv[1])
    if '--raw' in sys.argv:
        for line in (root/'episodes.jsonl').read_text().splitlines():
            row=json.loads(line)
            log=gzip.decompress((root/(row['label']+'.gz')).read_bytes()).decode()
            if row['release']:
                state,=[json.loads(s.removeprefix('JS: afterRelease ')) for s in log.splitlines()
                        if s.startswith('JS: afterRelease ')]
                assert state['mode']=='passive' and not row['firstMotor']
            assert all(row[k]==v for k,v in assess(log).items())
    if '--clips' in sys.argv:
        records={r['label']:r for r in map(json.loads,(root/'episodes.jsonl').read_text().splitlines())}
        for name,key in [('compare','reference-heavy-'),('injury','injury-3-0.5-')]:
            for i,role in enumerate(('authored','learned')):
                capture=root.parent/('p6-'+name)/role/'log'
                assert assess(capture.read_text())['trajectory']==records[key+str(i)]['trajectory']
    print(json.dumps(report(root),indent=2))

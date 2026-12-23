"""Check the frozen P6b records. Use --raw with the original player logs."""
import gzip
import json
import sys
from statistics import mean
from recovery import ROOT, assess
from recovery_gate import fit_gate
from recovery_limits import measure

folder=ROOT/'evidence/p6b'
threshold=fit_gate(folder/'calibration.jsonl')
rows={r['label']:r for r in map(json.loads,(folder/'validation.jsonl').read_text().splitlines())}
assert len(rows)==66
groups=[[rows[f'gate-{i}-{j}'] for j in range(3)] for i in range(22)]
for a,b,c in groups:
    assert a['scene']==b['scene']==c['scene'] and a['strength']==b['strength']==c['strength']==.5
    assert c['trajectory']==(a if c['sense'][0][7]<threshold else b)['trajectory']
    assert c['success'] or not (a['success'] or b['success'])
    assert not c['success'] or c['maxStep']<.06
assert groups[0][2]['slip']<.03 and groups[1][2]['success']
fresh=groups[2:]
assert len({a['scene'] for a,_,_ in fresh})==20
assert not {a['scene'] for a,_,_ in fresh} & {r['scene'] for r in map(json.loads,(folder/'calibration.jsonl').read_text().splitlines())}
paired=[g for g in fresh if all(r['success'] for r in g)]
summary=dict(threshold=threshold,success=[sum(r['success'] for r in batch) for batch in zip(*fresh)],
             matchedSuccess=len(paired),matchedSlipMM=[mean(r['slip'] for r in batch)*1000 for batch in zip(*paired)],
             learnedSuccessSlipMM=[mean(r['slip'] for r in batch if r['success'])*1000 for batch in list(zip(*fresh))[1:]])
if '--raw' in sys.argv:
    for name,row in rows.items():
        log=gzip.decompress((ROOT/'out/p6-error'/(name+'.gz')).read_bytes()).decode()
        assert assess(log)['trajectory']==row['trajectory']
        if not row['success']:
            state,=[json.loads(l.split(' ',2)[2]) for l in log.splitlines() if l.startswith('JS: afterRelease ')]
            assert state['mode']=='passive' and all(d['torque']==0 for d in state['drives'])
    for row in map(json.loads,(folder/'angles.jsonl').read_text().splitlines()):
        label=row.pop('label')
        assert measure(ROOT/'out/p6-knee2'/(label+'.gz'),*row.get('bounds',(None,None)))==row
    for api in ('opengl','vulkan'):
        log=(ROOT/'out/p6-guard'/('game-'+api+'.log')).read_text()
        assert assess(log)['trajectory']==groups[0][2]['trajectory']
print(json.dumps(summary,indent=2))

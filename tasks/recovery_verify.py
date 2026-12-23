"""Verify compact records or recheck full exported playback and support."""
import json
import sys
from recovery import ROOT
from recovery_falls import evaluate

folder=ROOT/'evidence/p6c'
def read(file):
    return [json.loads(l) for l in (folder/file).read_text().splitlines()]

grid=read('results.jsonl')
adaptive=read('adaptive.jsonl')
fresh=read('fresh.jsonl')
assert len(grid)==14 and len(adaptive)==5 and len(fresh)==6
choices=[r for r in grid if r['kick']==60 and r['outcome']=='walk']
assert min(choices,key=lambda r:abs(r['angle']))['angle']==30
assert any(r['angle']==120 and r['outcome']=='rejected' for r in grid)
for row in adaptive:
    before,=[g for g in grid if g['angle']==0 and g['kick']==row['kick']]
    assert before['fallDigest']==row['fallDigest']
    if row['kick']==60:
        assert before['release']==[53] and row['selected']==['JS: selected ReachB']
        assert row['outcome']=='walk' and row['walk']>.9
    else:
        assert before['outcome']==row['outcome']
assert {row['kick'] for row in fresh}=={55,57,59,61,63,65}
for row in fresh:
    a,b=row['pair']
    assert a['fallDigest']==b['fallDigest']
    assert a['outcome']!='walk' or b['outcome']=='walk'
print('fresh walk totals',*[sum(row['pair'][i]['outcome']=='walk' for row in fresh) for i in (0,1)])

if '--raw' in sys.argv:
    out=ROOT/'out/p6-reach'
    expected=evaluate(out/'kick60/log')
    for label in ('after/log','opengl.log','vulkan.log'):
        p=out/label
        assert evaluate(p)==expected
        lines=p.read_text().splitlines()
        rise=[json.loads(l[9:]) for l in lines if l.startswith('JS: rise ')]
        loads=[sum(r[j] for r in rise[50:65])*4 for j in (5,6)]
        assert min(loads)>100 and all(min(r[7:9])>0 for r in rise[-24:])
        print(label,loads)
    for row in fresh:
        for i,result in enumerate(row['pair']):
            assert evaluate(out/f"fresh-{row['kick']}-{i}"/'log')==result
    for label in ('side','chest','backward'):
        assert evaluate(out/label/'log')['outcome']==('walk' if label=='backward' else 'passive')

masses=read('masses.jsonl')
grid=read('grid.jsonl')
assert len(masses)==8 and len(grid)==27
for row in masses:
    a,b=row['pair']
    assert a['fallDigest']==b['fallDigest']
    assert a['outcome']!='walk' or b['outcome']=='walk'
    comparisons=[r for r in grid if r['mass']==row['mass'] and r['bone']==row['bone']]
    assert len(comparisons)==3 and all(r['fallDigest']==a['fallDigest'] for r in comparisons)
print('mass walk totals',*[sum(row['pair'][i]['outcome']=='walk' for row in masses) for i in (0,1)])
if '--raw' in sys.argv:
    for row in masses:
        for i,result in enumerate(row['pair']):
            assert evaluate(out/f"load-{row['bone']}-{row['mass']}-{i}"/'log')==result
    for api in ('opengl','vulkan'):
        log=(out/f'play-{api}.log').read_text()
        assert all(s in log for s in ('JS: selected ReachB','JS: motor [300,','finished 0','failed=0'))

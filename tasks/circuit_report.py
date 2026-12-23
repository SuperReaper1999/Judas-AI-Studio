"""Verify every recorded lap before reducing the matched test."""
from circuit_eval import *
from statistics import median

def report(p):
    rows=[json.loads(line) for line in (p/'laps.jsonl').read_text().splitlines()]
    raw={r['name']:r for r in rows}
    assert len(raw)==len(rows)==269
    best=json.loads((p/'locked.json').read_text())
    def verify(name,m,profile,case):
        r=raw[name]
        path=p/(name+'.json')
        assert r['map']==list(m) and r['profile']==list(profile) and r['case']==case and r['sha']==digest(path)
        d=json.loads(path.read_text())
        assert [s[0] for s in d]==list(range(45,d[-1][0]+1,3))
        assert all(abs(s[5])<=1 and 0<=s[6]<=1 and 0<=s[7]<=1 and not s[6]*s[7] for s in d)
        for key,v in assess(d,*m,case).items():
            assert r[key]==v
        return r
    costs=[]
    for i,profile in enumerate(PROFILES):
        train=[verify(f'train-{i}-{j}',m,profile,'nominal') for j,m in enumerate(TRAIN)]
        costs.append(sum(1000*(not r['complete'])+r['seconds']+10*r['steer_rms'] for r in train))
    assert best==list(PROFILES[costs.index(min(costs))])
    assert len(set(TEST))==100 and not set(TRAIN).intersection(TEST)
    groups={}
    for case in ['nominal']+CASES:
        groups[case]={}
        for tag,profile in [('base',BASE),('fit',best)]:
            laps=[verify(f'{case}-{i}-{tag}',m,profile,case) for i,m in enumerate(TEST if case=='nominal' else TEST[::49])]
            summary={k:sum(l[k] for l in laps) for k in ['complete','collision','departure','jump','intervention','refusal']}
            summary.update(n=len(laps),min_margin=min(l['clearance'] for l in laps),
                           max_stop=max(l['stop_m'] for l in laps))
            if case in ('wall','delay'):
                summary['min_gap']=min(l['wall_gap'] for l in laps)
            for k in ['seconds','stop_m','steer_rms','progress']:
                vs=[l[k] for l in laps]
                summary[k]=[min(vs),round(median(vs),6),max(vs)]
            print(case,tag,summary['complete'],summary['refusal'],summary['seconds'][1],summary['max_stop'],summary.get('min_gap',''))
            groups[case][tag]=summary
    for case,g in groups.items():
        assert g['fit']['collision']<=g['base']['collision']
        if case in REFUSED:
            assert g['fit']['refusal']==3
    assert groups['nominal']['fit']['complete']>=95
    (p/'groups.json').write_text(json.dumps(dict(costs=costs,profile=best,groups=groups),indent=2)+'\n')

if __name__=='__main__':
    report(Path(sys.argv[1]))

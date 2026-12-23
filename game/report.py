"""Summarize P4 presentation intervals separately from attributed captures."""
import csv
import itertools
import json
import math
import re
import sys
from pathlib import Path

root = Path(sys.argv[1])


def p(values, q):
    return sorted(values)[math.ceil(len(values)*q/100)-1]


def stats(values):
    result = {key:p(values, q) for key,q in [('p50',50),('p95',95),('p99',99),('max',100)]}
    for limit in [8.33,16.67]:
        misses = [v>limit for v in values]
        result[str(limit)] = [sum(misses),max((len(list(g)) for bad,g in itertools.groupby(misses) if bad),default=0)]
    return result


report = {}
for path in sorted(root.glob('*-*/present.csv')):
    directory = path.parent
    if 'profile' in directory.name:
        continue
    api, size, mode, repeat = directory.name.split('-')
    raw = (directory/'log').read_text()
    pattern = r'\[HarnessPresent\][^\n]*\n'
    lines = re.findall(pattern,raw)+re.sub(pattern,'',raw).splitlines()
    assert any(('Vulkan backend:' if api=='vulkan' else 'created OpenGL') in line for line in lines)
    counts = [dict(re.findall(r'(\w+)=(\S+)',s)) for s in lines if s.startswith('[HarnessPresent]')]
    rows = list(csv.DictReader(path.open()))
    assert len(counts)==len(rows)==1140 and all(r['swap_interval']=='0' for r in rows)
    assert all(r['width']+'x'+r['height']==size and r['steps']=='1' and r['discarded']==r['clipped']=='0'
               and int(r['visible'])==(10 if mode=='one' else 41) for r in counts)
    csv_rows = [s for s in lines if re.match(r'^\d+,',s)]
    assert len(csv_rows)==1140
    for line in csv_rows:
        row=line.split(',')
        assert all(abs(float(pos)-float(row[2]))<1e-5 for pos in row[19::6])
    item = report.setdefault(api+'-'+size,{}).setdefault(mode,dict(runs=[]))
    item['runs'].append(dict(warm=stats([float(r['interval_ms']) for r in rows[140:]]),
                             entry_ms=float(counts[0]['activeMs']),
                             prefix_max=max(float(r['interval_ms']) for r in rows[:140]),
                             rss_kib=int(next(s for s in lines if s.startswith('RSS ')).split()[1])))
    if repeat!='0':
        continue
    folder=root/(api+'-'+size+'-'+mode+'-profile-trace')
    if not folder.exists():
        folder=root/(api+'-'+size+'-'+mode+'-profile')
    trace=json.loads((folder/'trace.json').read_text())
    fixed, cpu, gpu = [], [], []
    for frame in trace['frames']:
        steps=frame['fixed']['steps']
        if not steps or frame['capture_boundary']:
            continue
        for s in frame['scopes']:
            if s['name']=='JudasJS fixedUpdate' and (steps[0]['id']-1)%3==0:
                fixed.append(s['inclusive_ns']/1e6)
            if s['name']=='World render submission':
                cpu.append(s['inclusive_ns']/1e6)
        gpu.extend(v['milliseconds'] for v in frame['gpu']['passes']
                   if v['pass']=='Main camera' and not v['pending'])
    assert len(fixed)>=35
    item.update(fixed_ms=stats(fixed),n=len(fixed),submit_p95_ms=p(cpu,95),
                gpu_p95_ms=p(gpu,95) if gpu else None)
for key, data in report.items():
    data['paired_p99_delta_ms']=[a['warm']['p99']-b['warm']['p99']
                                 for a,b in zip(data['learned']['runs'],data['authored']['runs'])]
print(json.dumps(report,indent=2))

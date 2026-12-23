"""Create a trusted local review panel from bounded numeric samples."""
import gzip
import json
import math
import os
from pathlib import Path
import re
import subprocess as sp
import sys

from lane import check, digest, guard
from tasks import bindings, load, reward

sdk,run,out=map(lambda p:Path(p).resolve(),sys.argv[1:])
guard(out.parent)
out.mkdir()
report=json.loads((run/'report.json').read_text())
raw=run/'episodes.jsonl.gz'
check(digest(raw)==report['raw'],'trace digest')
tasks=load(bindings())
check(digest(Path('tasks/axis.json'))==report['sources']['tasks/axis.json'],'stale bindings')
samples={}
with gzip.open(raw,'rt') as f:
    for line in f:
        label,name,item=json.loads(line)
        if (label,item['seed']) not in [('failed-control',0),('test/clone',20000)]:
            continue
        rows=[]
        for r in item['rows']:
            after=r['after']
            error,terms=reward(tasks[name],r['target'],after,r['action'])
            check(terms==r['terms'] and after[0]==6*(len(rows)+1),'reward alignment')
            values=[after[1],after[2],r['action'],error,-sum(terms),terms[2]]
            check(all(type(v) in (float,int) and math.isfinite(v) and abs(v)<10000 for v in values),'numeric bounds')
            rows.append(values)
        check(len(rows)==60,'requires full rollout')
        samples.setdefault(name,{})[label]=rows
names=[k for k,v in samples.items() if len(v)==2]
check(1<=len(names)<=8 and all(re.fullmatch('[a-z]{1,20}',n) for n in names),'task IDs')
labels=[n+(' (m)' if tasks[n]['objective']=='position' else ' (m/s)') for n in names]
data=[[samples[n][k] for k in ('failed-control','test/clone')] for n in names]
def literal(values):
    return json.dumps(values,allow_nan=False).replace('[','{').replace(']','}')
(out/'samples.h').write_text(f'#define TASKS {len(names)}\nstatic const char *names[]={literal(labels)};\n'
                             f'static const double rows[TASKS][2][60][6]={literal(data)};\n')
kit=sdk/'share/judas/editor-plugin/v1/include'
so=out/'review.so'
flags=['cc','-std=c11','-Wall','-Wextra','-Werror','-I',kit,'-I',out]
sp.run([*flags,'-shared','-fPIC','plugin/review.c','-o',so],check=True)
sp.run([*flags,'tests/review.c','plugin/review.c','-o',out/'check'],check=True)
sp.run([out/'check'],check=True)
project=sdk/'projects/ai_workshop/AI_Workshop.judasproj'
for api in ('opengl','vulkan'):
    base=out/api
    for marker in ('0.capture','0.resident','0.play','1.quit'):
        Path(str(base)+'.'+marker).touch()
    env=dict(os.environ,JUDAS_EDITOR_PLUGIN=str(so),JUDAS_GRAPHICS=api,
             JUDAS_EDITOR_AUTOTEST=str(base),JUDAS_EDITOR_AUTOTEST_PLUGIN='counter',
             XDG_CONFIG_HOME=str(out/'config'),XDG_DATA_HOME=str(out/'data'),SDL_AUDIODRIVER='dummy')
    log=out/(api+'.log')
    with log.open('w') as stream:
        sp.run([sdk/'judas_editor',project],cwd=out,env=env,stdout=stream,stderr=stream,timeout=120,check=True)
    check('ABI 1 leaves document unchanged: PASS' in log.read_text(),'ABI 1 enable and unload')

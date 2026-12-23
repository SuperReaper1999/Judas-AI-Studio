"""Exercise the public ABI callbacks, a forked worker and fresh controlled evaluation."""
from pathlib import Path
import json
import os
import socket
import subprocess as sp
import sys

root=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(root))
sys.path.insert(0,str(root/'worker'))
import train as launch
from tasks import episode
from lane import Runner, guard
import statistics

sdk=Path(sys.argv[1]).resolve()
parent, prefix=sys.argv[2:]
kit=sdk/'share/judas/editor-plugin/v1'
base=root/'out'/parent
before=(base/'checkpoint.json').read_bytes()
checkpoint=json.loads(before)['data']
best=json.loads((base/'result.json').read_text())['best']
guard(root/'out')
results={}
for mode in ['position','fork']:
    name=prefix+'-'+mode
    folder=root/'out'/name
    env=launch.environment(sdk,dict(id='worker'),name,f'{parent}:{best}' if mode=='fork' else None)
    sp.run(['cc','-std=c11','-Wall','-Wextra','-Werror','-I',kit/'include','tests/config.c',
            'plugin/train.c','-o',folder/'configure'],check=True)
    sp.run([folder/'configure',mode],env=env,check=True)
    a,b=socket.socketpair(socket.AF_UNIX,socket.SOCK_SEQPACKET)
    a.settimeout(20)
    with a,b,sp.Popen(json.loads(env['JUDAS_EDITOR_WORKER'])['argv'],stdin=b,stdout=b,env=env) as proc:
        a.send(b'v1 start')
        for i in range(40):
            msg=a.recv(256)
            assert msg,msg
            if msg.endswith(b' done'):
                break
            assert msg.endswith(b' progress'),msg
        assert proc.wait(timeout=5)==0
    result=json.loads((folder/'result.json').read_text())
    data=json.loads((folder/'checkpoint.json').read_text())['data']
    assert len(data['records'])==13
    if mode=='fork':
        assert data['records'][0]['w']==checkpoint['records'][best]['w']
        assert result['task']['objective']=='velocity'
    else:
        assert result['task']['objective']=='position'
    assert result['task']['weights'][2]==.1 and result['task']['range']==3
    assert (base/'checkpoint.json').read_bytes()==before
    results[mode]=result

# Select on validation only, before opening the untouched seed block.
runner=Runner(sdk/'judas_physics_runner')
try:
    for mode,result in results.items():
        for tag,w in [('authored',None),('candidate',result['candidate']['w'])]:
            rows=[episode(runner,result['task'],seed,w) for seed in range(31000,31100)]
            print(mode,tag,statistics.mean(r['error'] for r in rows),
                  sum(r['reason']=='boundary' for r in rows),flush=True)
            (root/'out'/(prefix+'-'+mode)/(tag+'.json')).write_text(json.dumps(rows))
finally:
    runner.close()

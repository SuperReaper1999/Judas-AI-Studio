"""Dedicated loopback test. Run inside the isolated SDK environment."""
import json
import os
import socket
import subprocess as sp
import sys
import time
from pathlib import Path

sdk, root, control = map(lambda a: Path(a).resolve(), sys.argv[1:])
root.mkdir()
with socket.socket() as sock:
    sock.bind(('127.0.0.1', 0))
    port = str(sock.getsockname()[1])
sp.run([sys.executable, '-B', 'game/export.py', sdk, root/'source',
        'evidence/p2/locked.json', port], check=True)
game = root/'source-game'
jobs = []


def launch(name, *args):
    base = root/name
    base.mkdir()
    env = dict(os.environ, SDL_AUDIODRIVER='dummy', JUDAS_GRAPHICS='opengl',
               XDG_DATA_HOME=str(base), XDG_CONFIG_HOME=str(base), XDG_STATE_HOME=str(base))
    with (base/'log').open('w') as log:
        jobs.append(sp.Popen(['stdbuf','-oL',*args], cwd=game, env=env,
                             stdout=log, stderr=sp.STDOUT))


def read(name):
    return (root/name/'log').read_text(errors='replace')


def wait(name, key):
    limit = time.monotonic()+20
    while key not in read(name):
        if any(p.poll() is not None for p in jobs) or time.monotonic()>limit:
            raise RuntimeError((name,key,read(name)[-500:]))
        time.sleep(.1)


clients = ['a','b','late']
try:
    launch('server',sdk/'judas_server',game/'game.judasproj',port,'55')
    wait('server','INPUTS 0')
    for client in clients:
        if client == 'late':
            wait('server','LANE [60,')
        launch(client,game/'judas')
        wait(client,'OBS ')
    wait('server','INPUTS 3')
    wait('server','LANE [237,')
    time.sleep(.4)
finally:
    for job in jobs:
        if job.poll() is None:
            job.terminate()
    for job in jobs:
        try:
            job.wait(timeout=5)
        except sp.TimeoutExpired:
            job.kill()
            job.wait()


def rows(text, prefix):
    return [json.loads(line.split(prefix)[1]) for line in text.splitlines() if prefix in line]


reference = rows(control.read_text(), 'JS: LANE ')
host = rows(read('server'), 'JS: LANE ')
assert len(reference)==80 and host[:80]==reference
for client in clients:
    log = read(client)
    observations = rows(log,'JS: OBS ')
    assert 'WRITE rejected TypeError' in log and 'JS: LANE ' not in log
    assert all(o[2]=='host' and o[0]>=0 for o in observations)
    assert observations[0][0] >= 60 if client=='late' else observations[0][0]<30
    assert observations[-1][0]>=230 and abs(observations[-1][1]-.499915004)<.001
    positions={int(line.split(',')[0])+1:float(line.split(',')[2])
               for line in control.read_text().splitlines() if line.split(',')[0].isdigit()}
    positions[0]=reference[0][1]
    matches=[abs(x-positions[t]) for t,x,_ in observations if t in positions]
    assert matches and max(matches)<1e-5
    print(client, len(observations), observations[0], observations[-1])

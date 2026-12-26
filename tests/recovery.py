"""Compare the serial ledger and inject faults only into isolated test workers."""
import hashlib
import json
import os
from pathlib import Path
import signal
import socket
import subprocess
import sys
import tempfile
import zlib

root = Path(__file__).resolve().parents[1]
sys.path.insert(0,str(root/'worker'))
import job

sdk = Path(sys.argv[1]).resolve()
folder = Path(sys.argv[2]).resolve()
cancelled = json.loads((folder/'cancelled.json').read_bytes())
completed = json.loads((folder/'checkpoint.json').read_bytes())['data']['records']
assert completed[:len(cancelled['records'])] == cancelled['records']
assert len(completed) == job.TOTAL
direct = Path(sys.argv[3]).resolve() if len(sys.argv) == 4 else root/'out/lane'
original = direct/'episodes.z'
if len(sys.argv) == 4 or original.exists():
    report = json.loads((direct/'report.json').read_text())
    for key in ('judas_physics_runner','SDK_MANIFEST.json'):
        assert report[key] == job.lane.digest(sdk/key), 'Use a fresh worker/lane.py reference from this SDK'
    records = zlib.decompress(original.read_bytes()).splitlines()
    assert len(records) == len(completed)
    for raw, stored in zip(records,completed):
        name, gains, row, trace = json.loads(raw)
        assert stored == [[name,gains,row['seed']],row,job.checksum(trace)]
    print('P2 original and restored progress, gains, outcomes and all trace digests match')


def fault(mode, directory):
    left, right = socket.socketpair(socket.AF_UNIX, socket.SOCK_SEQPACKET)
    left.settimeout(5)
    command = [sys.executable, '-I','-B',root/'worker/job.py',sdk,directory]
    proc = subprocess.Popen(command, stdin=right,stdout=right,start_new_session=True)
    right.close()
    try:
        left.sendall(b'v1 restore')
        reply = left.recv(128)
        if mode == 'corrupt':
            assert reply.endswith(b' checkpoint')
            return
        assert reply.endswith(b' progress'), reply
        if mode == 'hang':
            os.killpg(proc.pid, signal.SIGSTOP)
        os.killpg(proc.pid, signal.SIGKILL)
    finally:
        left.close()
        proc.wait(timeout=5)


with tempfile.TemporaryDirectory(dir=folder) as tmp:
    directory = Path(tmp)
    path = directory/'checkpoint.json'
    saved = job.encode(dict(data=cancelled, sha256=job.checksum(cancelled)))
    job.atomic_write(path, saved)
    for kind in ('crash','hang'):
        fault(kind, directory)
        assert path.read_bytes() == saved
    try:
        job.atomic_write(path,b'xx',cap=1)
        raise AssertionError('accepted oversized write')
    except OSError:
        assert path.read_bytes() == saved
    # Simulate a real interrupted commit after the temporary file is flushed.
    from unittest.mock import patch
    with patch.object(os, 'replace', side_effect=OSError('simulated quota')):
        try:
            job.atomic_write(path,b'other')
            raise AssertionError('expected failed replace')
        except OSError:
            assert path.read_bytes() == saved
    session = job.Session(sdk,directory)
    session.load()
    assert session.records == cancelled['records']
    job.atomic_write(path, saved.replace(b'"schema":1', b'"schema":2'))
    fault('corrupt', directory)
    print('Crash, stopped process group, one-byte cap, failed replace and corruption controls passed')

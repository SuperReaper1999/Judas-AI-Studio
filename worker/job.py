"""Local ABI 5 worker. No project-provided inputs, imports or executable choices."""
import fcntl
import hashlib
import json
import math
import os
from pathlib import Path
import select
import sys
import tempfile
import time

sys.path.insert(0, str(Path(__file__).resolve().parent))
import lane

TOTAL = 1920 + 150 + 500
CAP = 2 * 1024 * 1024


class Invalid(Exception):
    pass


class Cancel(Exception):
    pass


def encode(obj):
    return json.dumps(obj, allow_nan=False, sort_keys=True, separators=(',', ':')).encode()


def checksum(obj):
    return hashlib.sha256(encode(obj)).hexdigest()


def atomic_write(path, data, cap=CAP):
    if len(data) > cap:
        raise OSError('checkpoint exceeds policy')
    with tempfile.NamedTemporaryFile(dir=path.parent, prefix='.pending-', delete=False) as f:
        tmp = Path(f.name)
        try:
            f.write(data)
            f.flush()
            os.fsync(f.fileno())
            f.close()
            if tmp.read_bytes() != data:
                raise OSError('write mismatch')
            os.replace(tmp, path)
            directory = os.open(path.parent, os.O_DIRECTORY)
            try:
                os.fsync(directory)
            finally:
                os.close(directory)
        finally:
            tmp.unlink(missing_ok=True)


class Session:
    def __init__(self, sdk, directory):
        self.runner_path = sdk/'judas_physics_runner'
        self.root = directory
        self.path = directory/'checkpoint.json'
        self.records = []
        self.sequence = self.index = self.spent = 0
        self.metric = 0.
        self.started = time.monotonic()
        self.identity = [sys.version, *[lane.digest(file) for file in (
            Path(__file__), Path(lane.__file__), sdk/'SDK_MANIFEST.json', self.runner_path)]]

    def send(self, status):
        self.sequence += 1
        payload = f'v1 {self.sequence} {self.index} {TOTAL} {self.metric:.12g} {status}'.encode()
        if os.write(1, payload) != len(payload):
            raise BrokenPipeError()

    def load(self):
        if self.path.is_symlink() or not self.path.is_file() or self.path.stat().st_size > CAP:
            raise Invalid()
        obj = json.loads(self.path.read_bytes())
        data = obj['data']
        if (obj['sha256'] != checksum(data) or data['identity'] != self.identity or
                data['schema'] != 1 or not 0 <= data['elapsed'] < 900 or
                not isinstance(data['records'], list) or len(data['records']) > TOTAL):
            raise Invalid()
        self.records = data['records']
        self.spent = data['elapsed']

    def save(self):
        lane.guard(self.root.parent)
        data = dict(schema=1, identity=self.identity, elapsed=self.elapsed(), records=self.records)
        atomic_write(self.path, encode(dict(data=data, sha256=checksum(data))))

    def elapsed(self):
        return self.spent + time.monotonic() - self.started

    def boundary(self):
        if self.elapsed() >= 900:
            raise TimeoutError()
        if self.index % 160 == 0:
            self.save()
        if self.index == 1 or self.index % 10 == 0:
            self.send('progress')
        if not select.select([0], [], [], 0)[0]:
            return
        cmd = os.read(0,128)
        if cmd == b'v1 pause':
            self.save()
            self.send('paused')
            while not select.select([0], [], [], 1)[0]:
                self.send('progress')
            cmd = os.read(0,128)
            if cmd == b'v1 resume':
                return
        if cmd == b'v1 cancel':
            self.save()
            raise Cancel()
        raise Invalid()

    def evaluate(self, tag, gains, seeds):
        rows = []
        for seed in seeds:
            key = [tag, list(gains), seed]
            cached = self.index < len(self.records)
            if cached:
                stored, row, _ = self.records[self.index]
                if stored != key or row['seed'] != seed or not math.isfinite(row['score']):
                    raise Invalid()
            else:
                trace = []
                row = self.runner.episode(seed, gains, trace)
                self.records.append([key, row, checksum(trace)])
            self.index += 1
            self.metric = row['score']
            rows.append(row)
            if not cached:
                self.boundary()
        return rows

    def run(self):
        cmd = os.read(0,128)
        if cmd == b'v1 restore':
            self.load()
        elif cmd != b'v1 start' or self.path.exists():
            raise Invalid()
        lane.guard(self.root.parent)
        self.runner = lane.Runner(self.runner_path)
        try:
            policies = lane.population(self.evaluate, self.root.parent)
            lock = lane.select(self.evaluate, policies)
            scores = {name:lane.summary(self.evaluate(name, gains, range(20000,20100)))
                      for name,gains in lock['policies'].items()}
            if self.index != TOTAL:
                raise Invalid()
            self.save()
            atomic_write(self.root/'result.json', encode(dict(scores=scores, **lock)))
            self.metric = scores[lock['winner']]['score']
        finally:
            self.runner.close()


def main(sdk, directory):
    job = Session(sdk, directory)
    with (directory/'job.lock').open('a') as lock:
        try:
            fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
            job.run()
        except Cancel:
            job.send('cancelled')
        except (Invalid, KeyError, TypeError, ValueError, RecursionError, BlockingIOError):
            job.send('checkpoint')
        except OSError:
            job.send('storage')
        except RuntimeError as exc:
            job.send('storage' if str(exc) in ('reserve disk', 'Studio quota') else 'failed')
        else:
            job.send('done')


if __name__ == '__main__':
    main(*[Path(p).resolve() for p in sys.argv[1:]])

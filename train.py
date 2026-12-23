"""Explicit local launch of the reviewed task worker and editor panel."""
import argparse
import json
import os
from pathlib import Path
import re
import subprocess
import sys

ROOT = Path(__file__).resolve().parent


def build(sdk, kit):
    subprocess.run([sys.executable, '-B', sdk/'tools/package_sdk.py', 'verify',sdk], check=True)
    bundle = ROOT/'out/ai-studio.tasks'
    bundle.mkdir(parents=True, exist_ok=True)
    subprocess.run(['cc','-std=c11','-Wall','-Wextra','-Werror','-fPIC','-shared',
                    '-I',kit/'include',ROOT/'plugin/train.c','-o',bundle/'next.so'],check=True)
    subprocess.run([sys.executable, '-B', ROOT/'plugin/notices.py', sdk, bundle], check=True)
    (bundle/'next.so').replace(bundle/'plugin.so')
    (bundle/'plugin.json').write_text(json.dumps(dict(schema=1,id='ai-studio.tasks',version=1)))
    return json.loads(subprocess.check_output([sys.executable,'-B',kit/'bundle.py',bundle]))[0]


def environment(sdk, entry, name, fork=None):
    if not re.fullmatch(r'[a-z0-9_-]{1,48}', name):
        raise ValueError('use a short lowercase run ID')
    directory = ROOT/'out'/name
    if directory.is_symlink():
        raise ValueError('run directories cannot be links')
    directory.mkdir(mode=0o700, exist_ok=True)
    parent=directory/'parent.json'
    if fork:
        match=re.fullmatch(r'([a-z0-9_-]{1,48}):([0-9]|1[0-2])',fork)
        if not match or any(directory.iterdir()):
            raise ValueError('use a fresh name and parent-id:checkpoint (0..12)')
        source=directory.parent/match[1]
        checkpoint=source/'checkpoint.json'
        if source.is_symlink() or checkpoint.is_symlink() or checkpoint.stat().st_size>2**21:
            raise ValueError('invalid source')
        from worker import lane
        import hashlib
        envelope=json.loads(checkpoint.read_bytes())
        data=envelope['data']
        encoded=json.dumps(data,allow_nan=False,sort_keys=True,separators=(',',':')).encode()
        if hashlib.sha256(encoded).hexdigest()!=envelope['sha256'] or data['identity'][-2]!=lane.digest(ROOT/'worker/session.py'):
            raise ValueError('incompatible parent')
        reverse=data['identity'][-5][0]
        weights=data['records'][int(match[2])]['w']
        with parent.open('x') as fp:
            json.dump(dict(source=fork,digest=envelope['sha256'],reverse=reverse,w=weights),fp)
    args = [sys.executable,'-I','-B',str(ROOT/'worker/session.py'),str(sdk),str(directory)]
    env = {k:v for k,v in os.environ.items() if not k.startswith('JUDAS_EDITOR_')}
    env.update(STUDIO_TASK_DIR=str(directory), JUDAS_EDITOR_PLUGINS=json.dumps([entry]),
               JUDAS_EDITOR_WORKER=json.dumps(dict(owner=entry['id'],argv=args)))
    if parent.exists():
        if parent.is_symlink() or parent.stat().st_size>2048:
            raise ValueError('invalid fork')
        env['STUDIO_PARENT_MODE']=str(int(json.loads(parent.read_text())['reverse']))
    else:
        env.pop('STUDIO_PARENT_MODE',None)
    return env


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('sdk',type=Path)
    parser.add_argument('project',type=Path)
    parser.add_argument('name')
    parser.add_argument('--fork',help='parent-run:checkpoint, e.g. attempt1:4')
    parser.add_argument('--kit',type=Path,help='reviewed v1 kit directory for split development builds')
    parser.add_argument('--editor',type=Path,help='reviewed ABI 5 development editor')
    args = parser.parse_args()
    sdk = args.sdk.resolve()
    kit = args.kit or sdk/'share/judas/editor-plugin/v1'
    editor = args.editor or sdk/'judas_editor'
    env = environment(sdk, build(sdk, kit), args.name, args.fork)
    print('Review worker arguments before enabling the trusted panel:',env['JUDAS_EDITOR_WORKER'], flush=True)
    sys.exit(subprocess.call([editor.resolve(),args.project.resolve()], env=env))

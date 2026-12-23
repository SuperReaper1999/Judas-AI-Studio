"""Explicit local launch of the reviewed lane worker and editor panel."""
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
    bundle = ROOT/'out/ai-studio.lane'
    bundle.mkdir(parents=True, exist_ok=True)
    subprocess.run(['cc','-std=c11','-Wall','-Wextra','-Werror','-fPIC','-shared',
                    '-I',kit/'include',ROOT/'plugin/jobs.c','-o',bundle/'next.so'],check=True)
    subprocess.run([sys.executable, '-B', ROOT/'plugin/notices.py', sdk, bundle], check=True)
    (bundle/'next.so').replace(bundle/'plugin.so')
    (bundle/'plugin.json').write_bytes((ROOT/'plugin/jobs.json').read_bytes())
    return json.loads(subprocess.check_output([sys.executable,'-B',kit/'bundle.py',bundle]))[0]


def environment(sdk, entry, name):
    if not re.fullmatch(r'[a-z0-9_-]{1,48}', name):
        raise ValueError('use a short lowercase run ID')
    directory = ROOT/'out'/name
    if directory.is_symlink():
        raise ValueError('run directories cannot be links')
    directory.mkdir(mode=0o700, exist_ok=True)
    args = [sys.executable,'-I','-B',str(ROOT/'worker/job.py'),str(sdk),str(directory)]
    env = {k:v for k,v in os.environ.items() if not k.startswith('JUDAS_EDITOR_')}
    env.update(JUDAS_EDITOR_PLUGINS=json.dumps([entry]),
               JUDAS_EDITOR_WORKER=json.dumps(dict(owner=entry['id'],argv=args)))
    return env


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('sdk',type=Path)
    parser.add_argument('project',type=Path)
    parser.add_argument('name')
    parser.add_argument('--kit',type=Path,help='reviewed v1 kit directory for split development builds')
    parser.add_argument('--editor',type=Path,help='reviewed ABI 5 development editor')
    args = parser.parse_args()
    sdk = args.sdk.resolve()
    kit = args.kit or sdk/'share/judas/editor-plugin/v1'
    editor = args.editor or sdk/'judas_editor'
    env = environment(sdk, build(sdk, kit), args.name)
    print('Review worker arguments before enabling the trusted panel:',env['JUDAS_EDITOR_WORKER'], flush=True)
    sys.exit(subprocess.call([editor.resolve(),args.project.resolve()], env=env))

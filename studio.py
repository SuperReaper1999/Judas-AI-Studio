"""Open one reviewed AI Studio panel using a single installed Judas Linux SDK."""
import argparse
import hashlib
import json
import os
from pathlib import Path
import re
import shutil
import subprocess
import sys

import launch
import train

ROOT = Path(__file__).resolve().parent
VERSION = '2.6.0-alpha.1'
MANIFEST = '6747be755c29352fa8363a45f1250aaf0d7728f65753bd6fc3b84b899fd33ffb'
PROJECT = 'projects/ai_workshop/AI_Workshop.judasproj'


def installed_sdk():
    return Path.home()/'.local/share/Judas/SDKs'/VERSION


def inspect_sdk(sdk, renderer):
    """Preflight the selected directory. The package verifier checks its full inventory."""
    if not (sdk/'SDK_MANIFEST.json').is_file():
        raise ValueError(f'No packaged SDK at {sdk}. Use --sdk /absolute/path/to/linux-sdk.')
    if sdk == installed_sdk().resolve():
        digest = hashlib.sha256((sdk/'SDK_MANIFEST.json').read_bytes()).hexdigest()
        if digest != MANIFEST:
            raise ValueError(f'Expected the published Judas {VERSION} Linux SDK at {sdk}')
    build = json.loads((sdk/'BUILD_INFO.json').read_text())
    version = build['version']
    if (build['platform'], build['architecture']) != ('Linux', 'x86_64'):
        raise ValueError('Use the Linux x86-64 SDK')
    if tuple(map(int, version.split('.')[:2])) < (2, 5):
        raise ValueError('Use the Judas 2.5 or newer Linux SDK with the plugin kit')
    if renderer == 'vulkan' and not build.get('vulkan'):
        raise ValueError('This SDK has no Vulkan support. Use --renderer opengl.')
    kit = sdk/'share/judas/editor-plugin/v1'
    header = (kit/'include/JudasEditorPlugin.h').read_text()
    for macro, number in [('SIMULATION', 4), ('PROCESS', 5)]:
        if not re.search(rf'^#define\s+JUDAS_EDITOR_{macro}_ABI\s+{number}u?\b', header, re.M):
            raise ValueError(f'Public plugin ABI {number} missing from {kit}')
    for path in (sdk/'tools/package_sdk.py', kit/'bundle.py', sdk/'judas_editor',
                 sdk/'judas_physics_runner'):
        if not path.is_file() or path.resolve() != path:
            raise ValueError(f'Missing or external SDK component at {path}')
    return build, kit


def check(sdk, build):
    subprocess.run([sys.executable, '-B', sdk/'tools/package_sdk.py', 'verify', sdk],
                   check=True, stdout=subprocess.DEVNULL)
    for name in ('judas_editor', 'judas_physics_runner'):
        identity = subprocess.check_output([sdk/name, '--build-info-json'], timeout=15)
        if json.loads(identity) != build:
            raise ValueError(f'{name} does not belong to this build')
    print('Verified editor, physics runner and plugin kit (ABI 4 and 5).')


def prepare(sdk, kit, panel, run, fork):
    if panel == 'drop':
        subprocess.run(['bash', ROOT/'build.sh', sdk], cwd=ROOT, check=True)
        bundle = ROOT/'out/ai-studio'
        entry, = json.loads(subprocess.check_output([sys.executable, '-B', kit/'bundle.py', bundle]))
        return dict(os.environ, JUDAS_EDITOR_PLUGINS=json.dumps([entry]))
    # The worker owns checkpoint validation. Never start a new job in an unrelated folder.
    if not re.fullmatch(r'[a-z0-9_-]{1,48}', run):
        raise ValueError('Use a lowercase run ID of 1–48 letters, digits, underscores or hyphens')
    folder = ROOT/'out'/run
    if folder.parent.is_symlink() or folder.is_symlink():
        raise ValueError('Run folders cannot be links')
    if folder.exists() and any(folder.iterdir()):
        if any((folder/f).is_symlink() for f in ('settings', 'parent.json', 'checkpoint.json')):
            raise ValueError('Run files cannot be links')
        task = (folder/'settings').is_file() or (folder/'parent.json').is_file()
        if (panel == 'tasks') != task or not (task or (folder/'checkpoint.json').is_file()):
            raise ValueError('That folder belongs to another task. Use a fresh --run ID.')
    if panel == 'tasks':
        return train.environment(sdk, train.build(sdk, kit), run, fork)
    return launch.environment(sdk, launch.build(sdk, kit), run)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--sdk', type=Path, default=installed_sdk(), help='trusted Linux SDK directory')
    parser.add_argument('--project', type=Path, help='defaults to the bundled AI Workshop')
    parser.add_argument('--panel', choices=('tasks', 'lane', 'drop'), default='tasks')
    parser.add_argument('--renderer', choices=('opengl', 'vulkan'), default='opengl')
    parser.add_argument('--run', help='lowercase run ID, reuse it to restore a job')
    parser.add_argument('--fork', help='tasks only, parent-run:checkpoint and a fresh --run')
    parser.add_argument('--check', action='store_true', help='verify installation without starting the editor')
    args = parser.parse_args()
    if ((args.panel == 'drop' and args.run is not None)
            or (args.fork is not None and (args.panel != 'tasks' or not args.run))):
        parser.error('Drop uses no run ID. Forking requires --panel tasks and a fresh --run.')
    # Do not inherit test harnesses, native plugins, workers or a different engine root.
    for key in list(os.environ):
        if key.startswith(('JUDAS_', 'STUDIO_')):
            del os.environ[key]
    sdk = args.sdk.expanduser().resolve()
    build, kit = inspect_sdk(sdk, args.renderer)
    project = (args.project or sdk/PROJECT).expanduser().resolve()
    if project.suffix != '.judasproj' or not project.is_file():
        raise ValueError(f'Expected a Judas project file at {project}')
    if not shutil.which('cc') or not shutil.which('bash') or sys.version_info < (3, 11):
        raise ValueError('Install Python 3.11+, Bash and a C11 compiler (cc)')
    print(f"Judas {build['version']} ({build['source_revision']}) in {sdk}", flush=True)
    if args.check:
        check(sdk, build)
        return 0
    run = args.run if args.run is not None else args.panel + '-' + '-'.join(build['version'].split('.')[:2])
    # Each existing builder verifies this exact SDK before compiling the panel.
    env = prepare(sdk, kit, args.panel, run, args.fork)
    env.update(JUDAS_ENGINE_ROOT=str(sdk), JUDAS_GRAPHICS=args.renderer)
    if 'JUDAS_EDITOR_WORKER' in env:
        print('Review the worker before enabling the panel:', env['JUDAS_EDITOR_WORKER'], flush=True)
    return subprocess.call([sdk/'judas_editor', project], env=env, cwd=ROOT)


if __name__ == '__main__':
    try:
        sys.exit(main())
    except (OSError, ValueError, KeyError, subprocess.SubprocessError) as error:
        sys.exit(f'AI Studio could not start. {error}')

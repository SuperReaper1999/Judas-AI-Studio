"""Exercise the real packaged launch path, stopping before the GUI process starts."""
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
from unittest.mock import patch

root = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(root))
import studio

sdk = Path(sys.argv[1]).resolve()
args = ['studio.py', '--sdk', str(sdk)]
subprocess.run([sys.executable, '-B', *args, '--check'], cwd=root, check=True)


def invoke(argv):
    stale = dict(JUDAS_ENGINE_ROOT='/unused', JUDAS_TEST_SCRIPT='/unused',
                 JUDAS_EDITOR_PLUGIN='/unused', JUDAS_EDITOR_WORKER='invalid',
                 JUDAS_EDITOR_AUTOTEST='/unused', STUDIO_TASK_DIR='/unused')
    with patch.dict(os.environ, stale), patch.object(sys, 'argv', argv), \
            patch.object(subprocess, 'call', return_value=0) as editor:
        assert studio.main() == 0
        editor.assert_called_once()
        return editor.call_args


def rejected(argv, message):
    try:
        invoke(argv)
    except (ValueError, OSError) as exc:
        assert message in str(exc), exc
    else:
        raise AssertionError(argv)


(root/'out').mkdir(exist_ok=True)
with tempfile.TemporaryDirectory(prefix='sdk-', dir=root/'out') as directory:
    scratch = Path(directory)
    rejected(['studio.py', '--sdk', directory], 'No packaged SDK')
    (scratch/'SDK_MANIFEST.json').write_text('{}')
    (scratch/'BUILD_INFO.json').write_text(json.dumps(dict(platform='Linux', architecture='x86_64',
                                                          version='2.4.0-alpha.1')))
    rejected(['studio.py', '--sdk', directory], '2.5 or newer')
    with patch.object(studio, 'installed_sdk', return_value=scratch):
        rejected(['studio.py'], 'published Judas')
    rejected([*args, '--project', str(scratch/'missing.judasproj')], 'Expected a Judas project')
    rejected([*args, '--run', '../bad'], 'lowercase run ID')
    # Redirect only the run root. Keep actual Studio sources, SDK and compiled panels.
    with patch.object(studio, 'ROOT', scratch), patch.object(studio.launch, 'ROOT', scratch), \
            patch.object(studio.train, 'ROOT', scratch):
        # Reject before any plugin build or write in the supplied path.
        (scratch/'out').mkdir()
        (scratch/'out/link').symlink_to(scratch, target_is_directory=True)
        rejected([*args, '--run', 'link'], 'cannot be links')
        (scratch/'out/other').mkdir()
        keep = scratch/'out/other/authored'
        keep.write_bytes(b'keep')
        rejected([*args, '--run', 'other'], 'another task')
        assert keep.read_bytes() == b'keep'

    for panel, name, script in [('tasks', 'ai-studio.tasks', 'session.py'),
                                ('lane', 'ai-studio.lane', 'job.py'), ('drop', 'ai-studio', None)]:
        choices = [*args, '--panel', panel, '--renderer', 'vulkan']
        if script:
            run = Path(tempfile.mkdtemp(prefix='shared-', dir=root/'out'))
            choices.extend(['--run', run.name])
        try:
            call = invoke(choices)
            assert call.args[0] == [sdk/'judas_editor', sdk/studio.PROJECT]
            env = call.kwargs['env']
            assert env['JUDAS_ENGINE_ROOT'] == str(sdk) and env['JUDAS_GRAPHICS'] == 'vulkan'
            assert not {'JUDAS_EDITOR_PLUGIN', 'JUDAS_TEST_SCRIPT', 'JUDAS_EDITOR_AUTOTEST'} & env.keys()
            entry, = json.loads(env['JUDAS_EDITOR_PLUGINS'])
            assert entry['id'] == name and Path(entry['path']) == root/'out'/name/'plugin.so'
            if script:
                worker = json.loads(env['JUDAS_EDITOR_WORKER'])
                assert worker['owner'] == name
                assert worker['argv'] == [sys.executable, '-I', '-B', str(root/'worker'/script),
                                          str(sdk), str(run)]
            else:
                assert 'JUDAS_EDITOR_WORKER' not in env
            if panel == 'tasks':
                assert Path(env['STUDIO_TASK_DIR']) == run
            else:
                assert 'STUDIO_TASK_DIR' not in env
        finally:
            if script:
                run.rmdir()
print('Packaged panels, single SDK, explicit worker paths and rejected inputs passed')

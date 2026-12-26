"""Run after build.sh with a verified SDK and a fresh evidence directory."""
from pathlib import Path
import hashlib
import json
import os
import subprocess
import sys

sdk, out = (Path(x).resolve() for x in sys.argv[1:])
out.mkdir()
kit = sdk/'share/judas/editor-plugin/v1'
studio = Path('out/ai-studio').resolve()
project = sdk/'projects/ai_workshop/AI_Workshop.judasproj'
scene = project.parent/'Scenes/main.judas'
second = sdk/'projects/vehicle_v2_workshop/Vehicle_V2_Workshop.judasproj'
documents = (project, scene, second, second.parent/'Scenes/workshop.judas')
baseline = [path.read_bytes() for path in documents]
version = json.loads((sdk/'BUILD_INFO.json').read_text())['version']
renatus = tuple(map(int, version.split('.')[:2])) >= (2, 6)
env = {k:v for k,v in os.environ.items() if not k.startswith('JUDAS_')}
env.update(SDL_AUDIODRIVER='dummy', SDL_VIDEODRIVER='x11')
for key in ('CONFIG', 'CACHE', 'DATA', 'STATE'):
    env['XDG_'+key+'_HOME'] = str(out/key)

def run(name, args, **extra):
    log = out/(name+'.log')
    with log.open('w') as stream:
        subprocess.run(args, env=dict(env, **extra), cwd=out, stdout=stream, stderr=stream,
                       timeout=180, check=True)
    text = log.read_text()
    assert ': FAIL' not in text
    assert baseline == [path.read_bytes() for path in documents]
    print(name, 'passed', flush=True)
    return text

cc = ['cc', '-std=c11', '-Wall', '-Wextra', '-Werror', '-fPIC', '-I', kit/'include']
for sample in ('Drop', 'Counter', 'Review'):
    subprocess.run([*cc, '-shared', kit/'examples'/(sample+'.c'), '-o', out/(sample+'.so')], check=True)
subprocess.run([*cc, '-Djudas_editor_plugin=studio_descriptor', '-c', 'plugin/panel.c',
                '-o', out/'panel.o'], check=True)
subprocess.run([*cc, '-shared', 'tests/second.c', out/'panel.o', '-o', out/'second.so'], check=True)
entry, = json.loads(subprocess.check_output([sys.executable, '-B', kit/'bundle.py', studio]))
assert entry['id'] == 'ai-studio'
# The stock multi-panel driver requires specific fixture IDs.
panels = [dict(id='drop', path=str(out/'Drop.so')), dict(id='counter', path=str(out/'Counter.so')),
          dict(id='review', path=str(out/'Review.so'), requires={'counter':1}),
          dict(entry, id='twin')]
for api in ('opengl','vulkan'):
    reference = None
    for label, mode, outcome in (
        ('stock','drop','supported drop result'), ('first','drop','supported drop result'),
        ('second','drop','supported drop result'), ('cancel','drop-cancel','drop cancelled'),
        ('reset','drop-reset','project replacement retires drop'),
        ('unload','drop-unload','unload retires drop'),
        ('shutdown','drop-shutdown','quit while drop active'),
        ('comparison','drop','supported drop result'), ('multi','multi','independent simulation completed')):
        name = api+'-'+label
        options = dict(JUDAS_EDITOR_PLUGIN=str(out/'Drop.so') if label=='stock' else entry['path'])
        if label == 'comparison':
            options = dict(JUDAS_EDITOR_PLUGIN=str(out/'second.so'))
        if mode == 'multi':
            options = dict(JUDAS_EDITOR_PLUGINS=json.dumps(panels),
                           JUDAS_EDITOR_AUTOTEST_SECOND_PROJECT=str(second))
        text = run(name, [sdk/'judas_editor',project], JUDAS_GRAPHICS=api,
                   JUDAS_EDITOR_AUTOTEST=str(out/name), JUDAS_EDITOR_AUTOTEST_PLAY_CYCLES='1',
                   JUDAS_EDITOR_AUTOTEST_PLUGIN=mode, **options)
        assert outcome+': PASS' in text
        if mode == 'drop':
            line = next(s for s in text.splitlines() if s.startswith('[drop] steps='))
            reference = reference or line
            assert line == reference
            print(line)
        if mode != 'multi':
            assert 'drop preserved authored document: PASS' in text
        else:
            for check in ('edit and reload during job', 'independent job retirement',
                          'undo after panel unload', 'set shutdown'):
                assert check+': PASS' in text
            if renatus:
                assert 'project switch retires job and clears selection history: PASS' in text
        if label == 'comparison':
            result = next(s for s in text.splitlines() if s.startswith('Studio B result'))
            print(result)
            assert result.split()[3]=='240' and abs(float(result.split()[4])-.25)<.02
            assert float(result.split()[5]) > 9 and 'Studio A requested after B' in text

run('export', [sdk/'judas_export','--native',project,out/'cooked'])
game = out/'game'
(out/'cooked').rename(game)
assert not list(game.rglob('plugin.so')) and b'judas_editor_plugin' not in (game/'judas').read_bytes()
for api in ('opengl','vulkan'):
    script = out/(api+'.txt')
    script.write_text(f'FRAMES 32\nFRAME_SECONDS 0.016666667\nENTITY 1\nSCREENSHOT 28 {api}.png\n')
    log = run(api, [game/'judas'], JUDAS_GRAPHICS=api, JUDAS_TEST_SCRIPT=str(script))
    assert (out/(api+'.png')).is_file() and '\n31,' in log
print('Scene SHA-256', hashlib.sha256(baseline[1]).hexdigest())

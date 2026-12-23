set -eu
sdk=$(realpath "$1")
work=$(realpath "$2")
mkdir "$work"
cp -r LICENSE NOTICE launch.py plugin worker "$work"
mkdir "$work/home" "$work/tmp" "$work/out"
bwrap --unshare-net --die-with-parent --ro-bind /usr /usr --ro-bind /etc /etc --ro-bind /bin /bin --ro-bind /lib /lib --ro-bind /lib64 /lib64 --proc /proc --dev /dev --ro-bind "$sdk" /sdk --bind "$work" /work --bind "$work/tmp" /tmp --chdir /work --clearenv --setenv HOME /work/home --setenv PATH /usr/bin:/bin --setenv LC_ALL C.UTF-8 python3 -B - <<'PY'
import launch
from pathlib import Path
launch.build(Path('/sdk'),Path('/sdk/share/judas/editor-plugin/v1'))
PY
cd "$work"
python3 -B - "$sdk" <<'PY'
import launch,json,sys,subprocess
from pathlib import Path
sdk=Path(sys.argv[1])
kit=sdk/'share/judas/editor-plugin/v1'
entry,=json.loads(subprocess.check_output([sys.executable,'-B',kit/'bundle.py','out/ai-studio.lane']))
project=sdk/'projects/ai_workshop/AI_Workshop.judasproj'
for api in ('opengl','vulkan'):
    env=launch.environment(sdk,dict(entry,id='worker'),api)
    folder=Path.cwd()/'out'/api
    for key in ('DATA','CONFIG','CACHE','STATE'):
        env['XDG_'+key+'_HOME']=str(folder/key)
    env.update(SDL_AUDIODRIVER='dummy',SDL_VIDEODRIVER='x11',JUDAS_GRAPHICS=api,JUDAS_EDITOR_AUTOTEST_PLAY_CYCLES='1',JUDAS_EDITOR_AUTOTEST=str(folder/'cancel'),JUDAS_EDITOR_AUTOTEST_PLUGIN='worker-cancel')
    log=folder/'run.log'
    with log.open('w') as f:
        subprocess.run([sdk/'judas_editor',project],env=env,cwd=folder,stdout=f,stderr=f,check=True,timeout=100)
    assert 'worker and unchanged scene: PASS' in log.read_text()
    count=len(json.loads((folder/'checkpoint.json').read_text())['data']['records'])
    assert 0<count<1920
    print(api,count)
PY

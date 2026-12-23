"""Use the external Judas presentation observer on matched fixed-step routes."""
from pathlib import Path
import os
import subprocess as sp
import sys
import shutil

sdk, root, observer = [Path(v).resolve() for v in sys.argv[1:]]
profile_only = os.getenv('RETRACE') == '1'
if not profile_only:
    root.mkdir()
assert shutil.disk_usage(root).free > 6*1024**3
for variant in ([] if profile_only else ['learned','authored','one','disabled']):
    policy = 'evidence/p2/locked.json' if variant in ('learned','one') else root/variant
    sp.run([sys.executable,'-B','game/export.py',sdk,root/variant,policy,'0',
            '1' if variant=='one' else '32'],check=True)


def run(variant, phase):
    game=root/(variant+'-game')
    base=root/(api+'-'+size+'-'+variant+'-'+phase)
    if profile_only:
        base = base.with_name(base.name+'-trace')
    base.mkdir()
    env=dict(os.environ,SDL_AUDIODRIVER='dummy',XDG_CONFIG_HOME=str(root/'config'),
             XDG_DATA_HOME=str(root/'data'),XDG_STATE_HOME=str(root/'state'),
             JUDAS_GRAPHICS=api,JUDAS_WINDOW_SIZE=size,LD_PRELOAD=str(observer),
             JUDAS_TEST_SCRIPT=str(base/'route'),JUDAS_PRESENT_UNCAPPED='1',
             JUDAS_PRESENT_CAPTURE=str(base/'present.csv'))
    frames=1140
    extra=''
    if phase=='profile':
        frames=180
        env.update(JUDAS_PROFILE="1",JUDAS_PROFILE_OUTPUT=str(base/'trace.json'),JUDAS_PROFILE_DEPTH='10',
                   JUDAS_PROFILE_SCRIPTS='1',JUDAS_VULKAN_TRACE='1')
        extra='SCREENSHOT 140 shot.png\n'
    (base/'route').write_text(f'FRAMES {frames}\nPRESENT_ALL\nFRAME_SECONDS 0.016666667\nENTITY 1\n'+extra)
    with (base/'log').open('w') as f:
        sp.run(['/usr/bin/time','-f','RSS %M',game/'judas'],cwd=base,env=env,stdout=f,stderr=f,
               timeout=90,check=True)
    print(base.name,flush=True)


for api in ['opengl','vulkan']:
    for size in ['1280x720','1920x1080']:
        for variant in ['learned','one','disabled','authored']:
            run(variant,'profile')
        if profile_only:
            continue
        for i in range(3):
            for variant in (['learned','authored'] if i%2==0 else ['authored','learned']):
                run(variant,str(i))
        for variant in ['one','disabled']:
            run(variant,'0')

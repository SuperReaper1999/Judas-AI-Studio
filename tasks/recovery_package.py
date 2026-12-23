"""Capture and qualify the interactive integrated scene on the packaged SDK."""
import json
import os
import subprocess
import sys
from pathlib import Path
from types import SimpleNamespace
from recovery import ROOT, guard, patch
from recovery_checks import play
from recovery_reach import adapt
from recovery_shoulder import safe
from recovery_combined import motion
from recovery_route_check import check
from recovery_falls import evaluate


def run(engine,sdk):
    out=ROOT/'out/p6-combined'
    game=out/'game'
    js=game/'Assets/scripts/lab.js'
    stock=(engine/'tests/recovery_lab/lab.js').read_text()
    expected=motion(safe(stock))
    assert js.read_text()==expected
    env=dict(os.environ,XDG_CACHE_HOME=str(out/'cache'),XDG_CONFIG_HOME=str(out/'config'),
             XDG_DATA_HOME=str(out/'data'),SDL_AUDIODRIVER='dummy')
    env.pop('JUDAS_TEST_SCRIPT',None)
    t=SimpleNamespace(out=out,sdk=sdk,env=env)
    try:
        for name,code in [('previous',motion(adapt(stock))),('feedback',expected)]:
            js.write_text(code)
            play(t,game,out,name,'ACTION strike 1 20 23\n',705,capture=True)
        assert evaluate(out/'previous/log')['outcome']=='passive'
        reference=check(out/'unseen/log',.81,False)
        assert check(out/'feedback/log',.81,False)==reference
    finally:
        js.write_text(expected)
    for rate in (1,3):
        cmd=['ffmpeg','-v','error']
        for name in ('previous','feedback'):
            cmd+=['-framerate','20','-i',str(out/name/'f%03d.png')]
        filters=("[0:v][1:v]hstack=inputs=2,pad=1920:606:0:66:0x111923,"
                 "drawtext=text='Opening pose only   /   1.70 kg sole':fontsize=30:fontcolor=white:x=32:y=14,"
                 "drawtext=text='Live palm feedback   /   1.70 kg sole':fontsize=30:fontcolor=0x68e6cb:x=992:y=14,"
                 f"setpts={rate}*PTS")
        subprocess.run(cmd+['-filter_complex',filters,'-threads','2','-c:v','libx264','-pix_fmt','yuv420p',
                            '-crf','16','-movflags','+faststart',str(out/f'course{rate}.mp4')],check=True)
    guard(out)
    project=game/'lab.judasproj'
    subprocess.run([sdk/'judas_export','--native',project,out/'package'],env=env,timeout=180,check=True)
    (out/'package').rename(out/'portable')
    for api in ('opengl','vulkan'):
        guard(out)
        path=out/(api+'.log')
        with path.open('w') as log:
            subprocess.run(['./judas'],cwd=out/'portable',env=dict(env,JUDAS_GRAPHICS=api,JUDAS_TEST_SCRIPT=str(out/'unseen/route'),JUDAS_WINDOW_SIZE='1280x720'),stdout=log,stderr=subprocess.STDOUT,check=True,timeout=90)
        assert check(path,.81,False)==reference
        def trace(p):
            return [line for line in p.read_text().splitlines() if line.startswith('JS: ')]
        assert trace(path)==trace(out/'unseen/log')
        print(api,'player PASS',flush=True)
        prefix=str(out/('editor-'+api))
        for ext in ('.0.play','.0.resident','.0.drive','.1.quit'):
            Path(prefix+ext).touch()
        try:
            js.write_text(patch(expected,"if(input.pressed('strike'))","if(k===20 || input.pressed('strike'))"))
            with open(prefix+'.log','w') as log:
                subprocess.run([sdk/'judas_editor',project],cwd=out,timeout=150,check=True,
                               env=dict(env,JUDAS_GRAPHICS=api,JUDAS_EDITOR_AUTOTEST=prefix,JUDAS_EDITOR_AUTOTEST_PLAY_CYCLES='1',JUDAS_WINDOW_SIZE='1280x720'),
                               stdout=log,stderr=subprocess.STDOUT)
            text=Path(prefix+'.log').read_text()
            assert all(s in text for s in ['failed=0','finished 0','JS: selected ReachA','JS: feedback ','JS: motion [300,'])
            print(api,'editor PASS',flush=True)
        finally:
            js.write_text(expected)


if __name__=='__main__':
    run(*[Path(x).resolve() for x in sys.argv[1:3]])

"""SDK player comparisons and export of the interactive E-key lab."""
import json
import subprocess
import sys
from pathlib import Path
from types import SimpleNamespace
from recovery import ROOT, patch
from recovery_checks import play
from recovery_falls import evaluate
from recovery_reach import adapt

engine,sdk=[Path(x).resolve() for x in sys.argv[1:3]]
out=ROOT/'out/p6-reach'
import os
t=SimpleNamespace(out=out,sdk=sdk,env=dict(os.environ,XDG_CACHE_HOME=str(out/'cache'),XDG_CONFIG_HOME=str(out/'config'),XDG_DATA_HOME=str(out/'data'),SDL_AUDIODRIVER='dummy'))
game=out/'lab-fall'
js=game/'Assets/scripts/lab.js'
base=(engine/'tests/recovery_lab/lab.js').read_text()
assert js.read_text()==adapt(base)
try:
    for name,code in [('before',base),('after',adapt(base))]:
        js.write_text(code)
        play(t,game,out,name,'ACTION strike 1 20 23\n',600,capture=True)
        print(name,evaluate(out/name/'log'),flush=True)
finally:
    js.write_text(adapt(base))
for speed in [1,3]:
    filters=("[0:v][1:v]hstack=inputs=2,pad=1920:606:0:66:0x111923,"
             "drawtext=text='Authored recovery':fontsize=32:fontcolor=white:x=28:y=16,"
             "drawtext=text='Adaptive elbow reach':fontsize=32:fontcolor=0x68e6cb:x=988:y=16,"
             f"setpts={speed}*PTS")
    cmd=['ffmpeg','-v','error']
    for name in ('before','after'):
        cmd+=['-framerate','20','-i',str(out/name/'f%03d.png')]
    subprocess.run(cmd+['-filter_complex',filters,'-threads','2','-c:v','libx264','-pix_fmt','yuv420p','-crf','16','-movflags','+faststart',str(out/f'reach{speed}.mp4')],check=True)
subprocess.run([sdk/'judas_export','--native',game/'lab.judasproj',out/'package'],env=t.env,timeout=180,check=True)
(out/'package').rename(out/'portable')
for api in ('opengl','vulkan'):
    path=out/(api+'.log')
    with path.open('w') as f:
        subprocess.run(['./judas'],cwd=out/'portable',env=dict(t.env,JUDAS_GRAPHICS=api,JUDAS_TEST_SCRIPT=str(out/'kick60/route'),JUDAS_WINDOW_SIZE='1280x720'),stdout=f,stderr=subprocess.STDOUT,check=True,timeout=90)
    assert evaluate(path)==evaluate(out/'kick60/log')
    print(api,'PASS',flush=True)

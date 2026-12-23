"""Paired player replays and the original Recovery Lab acceptance checks."""
import argparse
import json
from pathlib import Path
import subprocess
import sys

from recovery import ROOT, ZERO, Trial, digest, guard, patch, script

def read_model(path, stock):
    model = json.loads(path.read_text())
    if model.get('schema') != 'studio.supported-tuck.v1' or model.get('stock') != digest(stock):
        raise ValueError('Recovery Lab source or schema mismatch')
    actions = model['actions']
    script(stock.read_text(), actions)
    return actions


def play(t, project, root, name, controls='', frames=452, capture=False, backend='opengl'):
    guard(t.out)
    case = root / name
    case.mkdir(parents=True)
    route = case / 'route'
    markers = f'FRAMES {frames}\nFRAME_SECONDS 0.016666667\n' + controls
    if capture:
        markers += ''.join(f'SCREENSHOT {i} f{i//3:03}.png\n' for i in range(2, frames-2, 3))
    route.write_text(markers)
    env = dict(t.env, JUDAS_TEST_SCRIPT=str(route), JUDAS_GRAPHICS=backend,
               JUDAS_WINDOW_SIZE='960x540' if capture else '480x270')
    with (case / 'log').open('w') as log:
        subprocess.run([t.sdk/'judas', project/'lab.judasproj'], cwd=case, env=env,
                       check=True, stdout=log, stderr=subprocess.STDOUT, timeout=75)
    if capture and sum(p.stat().st_size for p in case.glob('*.png')) >= 128*2**20:
        raise RuntimeError('capture budget exceeded')


def qualify(t, policy):
    for mode in ['blocked', 'supine', 'fall', 'slopes', 'flat']:
        root = t.out / mode
        game = root / 'game'
        subprocess.run([sys.executable, '-B', t.lab/'generate.py', game, mode],
                       check=True, env=t.env)
        with (root/'cook.json').open('w') as log:
            subprocess.run([t.sdk/'judas_model_import_cli', '--recipe',
                            game/'Imports/performer.judasimport'], stdout=log, env=t.env,
                           check=True, timeout=90)
        (game/'Assets/scripts/lab.js').write_text(script(t.original, policy))
        args = []
        if mode in ('blocked','supine'):
            play(t,game,root,mode)
            check = 'cases'
            args = [mode]
        elif mode == 'fall':
            for case in ('forward','backward','side','chest'):
                keys = 'ACTION strike 1 20 23\n'
                if case in ('backward','chest'):
                    keys += 'ACTION run 1 15 24\n'
                if case in ('side','chest'):
                    keys += 'ACTION jump 1 15 24\n'
                play(t,game,root,case,keys,780)
            check = 'falls'
        elif mode == 'slopes':
            for case in ('normal','uphill','downhill','across'):
                subprocess.run([sys.executable,'-B',t.lab/'grade.py', t.scene,
                                game/'Scenes/studio.judas',case], check=True)
                play(t,game,root,case)
            check = 'slopes'
        else:
            play(t,game,root,'normal')
            play(t,game,root,'moderate','ACTION jump 1 0 390\n')
            play(t,game,root,'weak','ACTION run 1 0 390\n')
            check = 'measure'
        subprocess.run([sys.executable,'-B',t.lab/(check+'.py'),root,*args],
                       check=True,env=t.env)
        print(mode, 'PASS', flush=True)


def compare(t, policy):
    # The stock test generator inherits an absent second Animation Studio scene.
    project=t.game/'lab.judasproj'
    data=json.loads(project.read_text())
    data['data']['exportScenes']=['Scenes/studio.judas']
    project.write_text(json.dumps(data,indent=2)+'\n')
    # These captures use the regular game camera and real fixed updates.
    injury=t.out.name=='p6-injury'
    mass=2.3+.16*3 if injury else 2.7
    t.scene.write_text(patch(t.base,'bone.7.mass 1.35\n',f'bone.7.mass {mass}\n'))
    original=t.original
    if injury:
        original=patch(original,"input.held('jump') ? .5 : 1","input.held('jump') ? .5 : 0.5")
    caption='2.78 kg   /   Arm A 50%' if injury else '2.70 kg'
    for name, actions in [('authored',ZERO),('learned',policy)]:
        t.js.write_text(script(original,actions))
        play(t,t.game,t.out,name,capture=True)
    common = ['ffmpeg','-v','error']
    for label in ['authored','learned']:
        common += ['-framerate','20','-i',str(t.out/label/'f%03d.png')]
    for speed, rate in [('normal',1),('slow',3)]:
        filters = ("[0:v]crop=640:540:160:0[a];[1:v]crop=640:540:160:0[b];"
                   "[a][b]hstack=inputs=2,pad=1280:596:0:56:0x111923,"
                   f"drawtext=text='Authored   /   Sole A {caption}':fontsize=24:fontcolor=white:x=20:y=14,"
                   f"drawtext=text='Learned   /   Sole A {caption}':fontsize=24:fontcolor=0x68e6cb:x=660:y=14,"
                   f"setpts={rate}*PTS")
        subprocess.run(common+['-filter_complex',filters,'-threads','2','-c:v','libx264',
                               '-pix_fmt','yuv420p','-crf','16','-movflags','+faststart',
                               str(t.out/(speed+'.mp4'))], check=True)


if __name__=='__main__':
    parser=argparse.ArgumentParser()
    parser.add_argument('engine',type=Path)
    parser.add_argument('sdk',type=Path)
    parser.add_argument('model',type=Path)
    parser.add_argument('mode',choices=['qualify','compare','injury'])
    args=parser.parse_args()
    engine = args.engine.resolve()
    policy = read_model(args.model,engine/'tests/recovery_lab/lab.js')
    task = Trial(engine,args.sdk.resolve(),ROOT/'out'/('p6-'+args.mode))
    (compare if args.mode!='qualify' else qualify)(task,policy)

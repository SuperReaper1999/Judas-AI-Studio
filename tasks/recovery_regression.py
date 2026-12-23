"""Re-run the earlier controls with the final combined control rules."""
from pathlib import Path
import sys
import shutil
import subprocess
from recovery import ROOT, Trial, script
from recovery_checks import play, read_model
from recovery_gate import guarded, fit_gate
from recovery_shoulder import safe
from recovery_falls import evaluate

if __name__=='__main__':
    t=Trial(*[Path(x).resolve() for x in sys.argv[1:3]],ROOT/'out/p6-check')
    source=guarded(script(safe(t.original),read_model(ROOT/'evidence/p6/policy.json',t.lab/'lab.js')),
                   fit_gate(ROOT/'evidence/p6b/calibration.jsonl'))
    for mode in ('flat','blocked','supine','slopes','fall'):
        root=t.out/mode
        game=root/'game'
        if mode=='fall':
            shutil.copytree(ROOT/'out/p6-shoulder/game',game)
        else:
            shutil.copytree(ROOT/'out/p6-qualify'/mode/'game',game)
        (game/'Assets/scripts/lab.js').write_text(source)
        if mode=='fall':
            for name,extra in [('forward',''),('backward','run'),('side','jump'),('chest','run jump')]:
                keys='ACTION strike 1 20 23\n'+''.join(f'ACTION {action} 1 15 24\n' for action in extra.split())
                play(t,game,root,name,keys,840)
                result=evaluate(root/name/'log')
                assert result['outcome']==('walk' if name in ('forward','backward') else 'passive')
                print(name,result['outcome'])
            continue
        if mode=='flat':
            play(t,game,root,'normal')
            play(t,game,root,'moderate','ACTION jump 1 0 390\n')
            play(t,game,root,'weak','ACTION run 1 0 390\n')
            args=['measure.py',root]
        elif mode=='slopes':
            for case in ('normal','uphill','downhill','across'):
                subprocess.run([sys.executable,'-B',t.lab/'grade.py',t.scene,
                                game/'Scenes/studio.judas',case],check=True)
                play(t,game,root,case)
            args=['slopes.py',root]
        else:
            play(t,game,root,mode)
            args=['cases.py',root,mode]
        subprocess.run([sys.executable,'-B',t.lab/args[0],*args[1:]],check=True,env=t.env)
        print(mode,'PASS')

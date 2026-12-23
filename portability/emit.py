"""Emit the P8 game from the reviewed P4 lane. Reject unknown execution profiles."""
from pathlib import Path
import json,sys,shutil,hashlib
root=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(root/'game'))
from policy import select

def emit(target,manifest,output):
    targets={'linux-x86_64','android-arm64-v8a-api26','firefox-webgl2','chromium-webgl2'}
    if target not in targets:
        raise ValueError(f'Unqualified device profile {target}. Linux hosts only for editing.')
    if not isinstance(manifest,dict) or type(manifest.get('version')) is not int or manifest!={'version':1,'inputs':['position_error_m','velocity_mps'],'operators':['mul','sub','clamp']}:
        raise ValueError('Unsupported policy schema, units or operators. Expected P8 two gains, subtraction and saturation.')
    policy=select(root/'evidence/p2/locked.json')
    if policy[-1]!='search43-v1':
        raise ValueError('Frozen gains missing or altered')
    output.mkdir()
    shutil.copytree(Path(__file__).with_name('fixture'),output,dirs_exist_ok=True)
    # Preserve the P4 generator’s final empty scene record.
    with (output/"Scenes/lane.judas").open("a") as scene:
        print(file=scene)
    js=output/'Assets/replay.js'
    js.write_text(Path(__file__).with_name('portable.js.in').read_text().replace('POLICY',json.dumps(policy)))
    return hashlib.sha256(js.read_bytes()).hexdigest()

if __name__=='__main__':
    print(emit(sys.argv[1],json.loads(Path(sys.argv[2]).read_text()),Path(sys.argv[3])))

"""Run offline controls against a fresh generated fixture and its real logs."""
import json,sys,tempfile
from pathlib import Path
from emit import emit
from verify import check

def rejected(fn,*args):
    try:fn(*args)
    except (ValueError,AssertionError):return
    raise RuntimeError('accepted invalid test')

if __name__=='__main__':
    if not __debug__:raise RuntimeError('Assertions required')
    p=Path(sys.argv[1]).resolve()
    manifest=json.loads(Path(__file__).with_name('policy.json').read_text())
    with tempfile.TemporaryDirectory(dir=p) as tmp:
        root=Path(tmp)
        bad=root/'invalid'
        rejected(emit,'android-armeabi-v7a',manifest,bad)
        rejected(emit,'windows-x86',manifest,bad)
        rejected(emit,'firefox-webgl2',dict(manifest,operators=['conv2d']),bad)
        rejected(emit,'chromium-webgl2',dict(manifest,inputs=['km/h']),bad)
        rejected(emit,'linux-x86_64',dict(manifest,version=True),bad)
        assert not bad.exists()
        for target in ('linux-x86_64','android-arm64-v8a-api26','firefox-webgl2','chromium-webgl2'):
            dest=root/target
            print(target,emit(target,manifest,dest))
            for f in dest.rglob('*'):
                if f.is_file():assert f.read_bytes()==(p/'game3'/f.relative_to(dest)).read_bytes()
        first=p/'ref-first.log'
        reload=p/'ref-reload.log'
        check(first,first,reload)
        rejected(check,first,first,first)
        for token,wrong in [('JS: PV [0,','JS: PV [1,'),('JS: PT [300,','JS: PT [302,'),('"authored"','"search43-v1"')]:
            bad.write_text(first.read_text().replace(token,wrong,1))
            rejected(check,first,bad,reload)
        print('Rejected five unsupported profiles, a fresh restart, shifted vectors, a missed decision and incorrect fallback.')

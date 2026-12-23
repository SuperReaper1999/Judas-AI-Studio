"""Preserve target proof without personal profiles or device identifiers."""
import hashlib,sys,json
from pathlib import Path
from zipfile import ZipFile
from verify import check
import io,contextlib

def fingerprint(f):
    with f.open('rb') as s:
        return hashlib.file_digest(s,'sha256').hexdigest()

def trace(directory):
    first,reload=[directory/(n+'.log') for n in ('first','reload')]
    printed=io.StringIO()
    with contextlib.redirect_stdout(printed):
        check(p/'ref-first.log',first,reload)
    return json.loads(printed.getvalue())

if __name__=='__main__':
    if not __debug__:raise RuntimeError('Assertions required')
    p=Path(sys.argv[1])
    root=Path(__file__).resolve().parents[1]
    web=p/'web'
    receipt=json.loads((web/'BROWSER_BUILD.json').read_text())
    assert receipt['scripting']=='native' and not receipt['engine']['source_dirty']
    assert receipt['linkMapSha256']==fingerprint(p/'web-build/browser-native-player.map')
    assert receipt['generatedUnitSha256']==fingerprint(p/'web-build/JudasBrowserProject.cpp')==fingerprint(p/'ndk/JudasAndroidProject.cpp')
    report=dict(engine=receipt['engine']['source_revision'],unit=receipt['generatedUnitSha256'],
        checkpoint=fingerprint(root/'evidence/p2/locked.json'),browserReceipt=fingerprint(web/'BROWSER_BUILD.json'),
        browserLinkMap=receipt['linkMapSha256'],browserFiles=receipt['files'])
    for name,d in zip(('firefox','chromium'),sys.argv[2:4]):
        directory=p/d
        report[name]=dict(version=(directory/'first.log').read_text().splitlines()[0],**trace(directory))
    report['browserBytes']=sum(f.stat().st_size for f in web.rglob('*') if f.is_file())
    if len(sys.argv)>4:
        apk=p/'StudioLane.apk'
        mobile=json.loads(apk.with_suffix('.build.json').read_text())
        assert mobile['sha256']==fingerprint(apk) and mobile['generatedUnitSha256']==report['unit']
        assert mobile['scripting']=='native' and mobile['abis']==['arm64-v8a']
        assert mobile['linkMapSha256']['arm64-v8a']==fingerprint(p/'ndk/android-arm64-v8a/android-native-player.map')
        verified=json.loads((p/'verified.json').read_text())
        assert verified['passed'] and verified['engine']['arm64-v8a']['source_revision']==report['engine']
        report['androidBuild']={k:mobile[k] for k in ['linkMapSha256','ndk','permissions','minSdk','targetSdk','developmentSigning']}
        with ZipFile(apk) as z:
            files=z.namelist()
            assert {n.split('/')[1] for n in files if n.startswith('lib/') and n.endswith('.so')}=={'arm64-v8a'}
            assert not any(n.endswith(('.py','plugin.so')) for n in files)
            report['android']=dict(apk=fingerprint(apk),bytes=apk.stat().st_size,
                receipt=fingerprint(apk.with_suffix('.build.json')),
                notices={n:hashlib.sha256(z.read(n)).hexdigest() for n in files if 'license' in n.lower() or 'notices' in n.lower()},
                **trace(p/sys.argv[4]))
    print(json.dumps(report,indent=2))

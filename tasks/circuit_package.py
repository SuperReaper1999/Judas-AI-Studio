"""Exercise the packaged SDK and leave the generated Studio Circuit for local Play."""
from circuit_eval import *
import subprocess,os

def samples(log):
    return [json.loads(s[11:]) for s in log.read_text().splitlines() if s.startswith('JS: sample ')]

def qualify(t,evidence):
    profile=json.loads((evidence/'locked.json').read_text())
    m=TEST[49]
    t.create(*m,profile)
    # The fixture is one episode with no mid-lap restoration.
    with t.proj.open('a') as f:
        f.write('\nsave-mode "off"\n')
    hud=next((t.game/'Assets/UI').glob('*.judasui'))
    layout=json.loads(hud.read_text())
    panel,label=layout['data']['elements'][1:]
    assert label['id']=='telemetry'
    panel['size']=[600,52]
    label['size']=[570,32]
    hud.write_text(json.dumps(layout))
    reference=json.loads((evidence/'nominal-49-fit.json').read_text())
    assert assess(reference,*m,'nominal')['complete']
    guard(t.out)
    subprocess.run([t.sdk/'judas_export','--native',t.proj,t.out/'package'],env=t.env,check=True,timeout=180)
    portable=t.out/'relocated'
    (t.out/'package').rename(portable)
    proofs={}
    for api in ('opengl','vulkan'):
        env=dict(t.env,JUDAS_GRAPHICS=api,JUDAS_WINDOW_SIZE='1280x720')
        guard(t.out)
        for override in (False,True):
            label=api+('-manual' if override else '-lap')
            route=t.out/(label+'.route')
            route.write_text('FRAMES 380\nFRAME_SECONDS 0.083333333\n'+
                ('ACTION vehicle_brake 1 45 50\n' if override else '')+
                f'SCREENSHOT 40 {api}-approach-{int(override)}.png\nSCREENSHOT 90 {api}-turn-{int(override)}.png\n')
            log=t.out/(label+'.log')
            with log.open('w') as f:
                subprocess.run(['./judas'],cwd=portable,env=dict(env,JUDAS_TEST_SCRIPT=str(route)),stdout=f,stderr=subprocess.STDOUT,timeout=100,check=True)
            d=samples(log)
            if override:
                assert d[-1][11]=='manual' and max(r[3] for r in d)>4 and all(r[3]<.15 for r in d[-10:])
            else:
                assert d==reference
            proofs[label]=assess(d,*m,'nominal')
            print(label,proofs[label],flush=True)
        prefix=str(t.out/('editor-'+api))
        for ext in ('.0.play','.0.resident','.0.drive','.1.quit'):
            Path(prefix+ext).touch()
        log=Path(prefix+'.log')
        err=log.with_suffix('.err')
        with log.open('w') as f,err.open('w') as diagnostics:
            subprocess.run([t.sdk/'judas_editor',t.proj],cwd=t.out,env=dict(env,JUDAS_EDITOR_AUTOTEST=prefix,JUDAS_EDITOR_AUTOTEST_PLAY_CYCLES='1'),stdout=f,stderr=diagnostics,check=True,timeout=150)
        assert all(s in log.read_text()+err.read_text() for s in ('finished 0','diagnostics=0','failed=0'))
        d=samples(log) or samples(err)
        assert d and d[-1][0]>=450 and d[-1][4]>=14 and d[-1][3]>4
        proofs['editor-'+api]=d[-1]
        print('Editor Play',api,d[-1],flush=True)
    (t.out/'entry.json').write_text(json.dumps(proofs,indent=2)+'\n')
    guard(t.out)

if __name__=='__main__':
    qualify(Bench(*[Path(x).resolve() for x in sys.argv[1:3]],sys.argv[3]),Path(sys.argv[4]).resolve())

"""Local review helper. Inspect files statically. Do not execute packages or modify receipts."""
import hashlib
import json
from pathlib import Path
import re
import subprocess
import sys
from zipfile import ZipFile

base=sys.argv[4] if len(sys.argv)>4 else 'HEAD'
sdk,p8,run=map(Path,sys.argv[1:4])
def sha(p):
    with p.open('rb') as f:
        return hashlib.file_digest(f,'sha256').hexdigest()

def is_elf(p):
    with p.open('rb') as f:
        return f.read(4)==b'\x7fELF'

def elf(p):
    text=subprocess.check_output(['readelf','-d',p],text=True,env={'LC_ALL':'C','PATH':'/usr/bin:/bin'})
    return dict(sha256=sha(p),needed=re.findall(r'NEEDED.*?\[(.*?)\]',text))

def notices(root):
    return {str(p.relative_to(root)):sha(p) for p in sorted(root.rglob('*')) if p.is_file()
            and (re.search(r'license|copyright|notice|copying|third_party|provenance|apache-2|gpl-3',str(p.relative_to(root)),re.I)
                 or p.name in ('NOTICE','JUDAS-MIT.txt')) and p.suffix.lower() not in ('.png','.judasmeta')}

def package(root):
    return dict(binary=elf(root/'judas'),notices=notices(root/'engine'),
                assets=[item['path'] for item in json.loads((root/'DEPENDENCIES.json').read_text())['included']],
                dependencyReceipt=sha(root/'DEPENDENCIES.json'),buildReceipt=sha(root/'BUILD_PROVENANCE.json'))

tracked=subprocess.check_output(['git','ls-tree','-r','--name-only',base],text=True).splitlines()
result={'source':base,'files':len(tracked),'sdk':dict(manifest=sha(sdk/'SDK_MANIFEST.json'),
        binaries={p.name:elf(p) for p in sorted(sdk.glob('judas*')) if p.is_file() and is_elf(p)},
        notices=notices(sdk)),'bundles':{},'games':{}}
for name,bundle in [('drop','ai-studio'),('jobs','ai-studio.lane'),('tasks','ai-studio.tasks')]:
    folder=run/name/'out'/bundle
    result['bundles'][bundle]=dict(binary=elf(folder/'plugin.so'),notices=notices(folder))
for name,path in [('lane','live42/play-learned'),('clone','clone51/game'),('hinge','rod2/validation-game'),
                  ('recovery','p6-combined/portable'),('circuit','p7play/relocated')]:
    result['games'][name]=package(Path('out')/path)
record=json.loads(Path('evidence/p8/targets.json').read_text())
web=p8/'web'
assert sha(web/'BROWSER_BUILD.json')==record['browserReceipt']
for name,digest in record['browserFiles'].items():
    assert sha(web/name)==digest
result['browser']=dict(receipt=record['browserReceipt'],notices=notices(web))
apk=p8/'StudioLane.apk'
assert sha(apk)==record['android']['apk']
with ZipFile(apk) as z:
    for name,digest in record['android']['notices'].items():
        assert hashlib.sha256(z.read(name)).hexdigest()==digest
    native={n:hashlib.sha256(z.read(n)).hexdigest() for n in z.namelist() if n.endswith('.so')}
result['android']=dict(apk=sha(apk),native=native,notices=record['android']['notices'])
print(json.dumps(result,indent=2,sort_keys=True))

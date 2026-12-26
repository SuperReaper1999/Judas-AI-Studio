import sys,math,json,shutil,subprocess,os,re,time,hashlib
from pathlib import Path
from recovery import ROOT,guard,patch,digest

def obj(n,name,pos,body=''):
    return f'object {n} "{name}"\n'+body+'  position '+' '.join(map(str,pos))+'\n  rotation 1 0 0 0\n  scale 1 1 1\nend\n\n'

def points(rx,rz):
    return [(rx*math.cos(i*math.pi/32),-rz*math.sin(i*math.pi/32)) for i in range(64)]

class Bench:
    def __init__(self,engine,sdk,name):
        self.out=ROOT/'out'/name
        self.out.mkdir()
        guard(self.out)
        self.sdk=sdk
        self.game=self.out/'game'
        self.source=engine/'projects/vehicle_v2_workshop'
        # Installed workshops can be read-only. Only the new working copy is editable.
        shutil.copytree(self.source,self.game,copy_function=shutil.copyfile)
        for directory, _, _ in os.walk(self.game):
            folder=Path(directory)
            folder.chmod(folder.stat().st_mode | 0o200)
        self.proj=self.game/'Vehicle_V2_Workshop.judasproj'
        self.proj.write_text(self.proj.read_text().replace('Vehicles V2 Workshop','Studio Circuit'))
        self.scene=self.game/'Scenes/workshop.judas'
        self.js=self.game/'Assets/Scripts/workshop.js'
        self.js.write_text(Path(__file__).with_name('circuit.js').read_text())
        s=self.scene.read_text()
        self.base=s[:s.index('object 3 "')].replace('45 0.5 140','48 0.5 48').replace('-15 -0.5 -20','0 -0.5 0')
        self.car=s[s.index('object 100 "'):s.index('object 200 "')]
        self.ctrl=s[s.index('object 1000 "'):]
        self.env=dict(os.environ,SDL_AUDIODRIVER='dummy',XDG_CONFIG_HOME=str(self.out/'config'),XDG_DATA_HOME=str(self.out/'data'),XDG_CACHE_HOME=str(self.out/'cache'),JUDAS_GRAPHICS='opengl',JUDAS_WINDOW_SIZE='480x270')
    def create(self,rx=15,rz=17,policy=(1,9,4),case='nominal',trace=True):
        route=points(rx,rz)
        s=self.base+patch(self.car,'position -14 1 12',f'position {rx} 1 0')
        def box(n,label,x,z,w,l,color,y=.012,h=.01,yaw=0,parent='',solid=False):
            b=self.base.split('"Ground"\n')[1].split('  position')[0]
            if not solid:
                b=b.split('  body static')[0]
            b=parent+b.replace('48 0.5 48',f'{w} {h} {l}').replace('0.2 0.29 0.22',color)
            return obj(n,label,(x,y,z),b).replace('rotation 1 0 0 0',f'rotation {math.cos(yaw/2)} 0 {math.sin(yaw/2)} 0')
        if case=='wheel':
            s=re.sub(r'object 101 "[\s\S]*?(?=object 103 ")','',s)
        if case=='door':
            s=patch(s,'body.compound-count 2','body.compound-count 3\n  body.compound-box 1.1 .18 0 .45 .33 .07')
            s+=box(990,'Door',1.1,0,.45,.07,'.2 .6 .6',.18,.33,parent='  parent 100\n')
        if case=='grip':
            s=s.replace('wheel.friction 1.05','wheel.friction .65')
        if case=='loose':
            s=s.replace('body.friction .8','body.friction .5',1)
        if case=='damage':
            s=patch(s,'[800,65],[2500,150],[5000,120]','[800,46],[2500,105],[5000,84]')
        if case=='heavy':
            s=patch(s,'body.mass 500','body.mass 650')
        for i,(x,z) in enumerate(route):
            u,v=route[(i+1)%64]
            yaw=math.atan2(u-x,v-z)
            s+=box(300+i,'Centre',x,z,.09,.32,'.98 .8 .36',.035,yaw=yaw)
            s+=box(400+i,'Lane',(x+u)/2,(z+v)/2,3.8,math.hypot(u-x,v-z)/2+.36,'.13 .14 .16',yaw=yaw)
            if i==9 and case in ('wall','delay'):
                s+=box(900,'Barrier',x,z,4,.25,'.9 .12 .03',1,1,yaw,solid=True)
        if trace:
            s+=obj(998,'Recorder',(0,0,0))
        s+=obj(999,'Range sensor',dict(delay=(2,0,.12),lost=(0,1,0),stale=(8,0,0)).get(case,(0,0,0)))
        s+=patch(self.ctrl,'position 0 0 0','position '+' '.join(map(str,policy)))
        self.scene.write_text(s)
    def play(self,name,frames=380,extra=''):
        guard(self.out)
        route=self.out/'route'
        route.write_text(f'FRAMES {frames}\nFRAME_SECONDS 0.083333333\n{extra}')
        p=subprocess.run([self.sdk/'judas',self.proj],env=dict(self.env,JUDAS_TEST_SCRIPT=str(route)),cwd=self.out,stdout=subprocess.PIPE,stderr=subprocess.STDOUT,timeout=80)
        if p.returncode or b'JS: sample ' not in p.stdout:
            (self.out/'failure').write_bytes(p.stdout)
            p.check_returncode()
        data=[json.loads(l[11:]) for l in p.stdout.decode().splitlines() if l.startswith('JS: sample ')]
        (self.out/(name+'.json')).write_text(json.dumps(data))
        assert data and all(b[0]-a[0]==3 for a,b in zip(data,data[1:]))
        return data

"""Fit a short elbow gathering pose using real settled landings."""
import base64, json, math, struct, subprocess, sys
from pathlib import Path
from recovery import Trial, ROOT, patch
from recovery_checks import play
from recovery_falls import evaluate

def adjust(g,angle,side):
    uri=g['buffers'][0]['uri']
    header,encoded=uri.split(',',1)
    buf=bytearray(base64.b64decode(encoded))
    rise=next(a for a in g['animations'] if a['name']=='Rise')
    for ch in rise['channels']:
        joint=g['nodes'][ch['target']['node']]['name']
        if joint not in ('Elbow'+side,'Palm'+side):continue
        acc=g['accessors'][rise['samplers'][ch['sampler']]['output']]
        view=g['bufferViews'][acc['bufferView']]
        assert acc['type']=='VEC4' and acc['componentType']==5126 and 'byteStride' not in view
        for i,scale in enumerate([1,.4]):
            off=view['byteOffset']+acc.get('byteOffset',0)+16*i
            x,y,z,w=struct.unpack_from('<4f',buf,off)
            a=-math.radians(angle*scale)/2
            c,s=math.cos(a),math.sin(a)
            # Postrotate elbow and cancel in the palm's local frame.
            q=(c*x+s*w,c*y+s*z,c*z-s*y,c*w-s*x) if joint.startswith('Elbow') else (c*x-s*w,c*y+s*z,c*z-s*y,c*w+s*x)
            struct.pack_into('<4f',buf,off,*q)
    g['buffers'][0]['uri']=header+','+base64.b64encode(buf).decode()

def run(t,kick,angles):
    game=t.out/'game'
    src=game/'Sources/performer.gltf'
    js=game/'Assets/scripts/lab.js'
    js.write_text(patch(t.original,'35 : -60','35 : -'+str(kick)))
    for angle in angles:
        g=json.loads(t.source)
        if angle:adjust(g,angle,'B')
        src.write_text(json.dumps(g))
        name=f'press-{kick}-{angle}'
        with (t.out/(name+'.cook')).open('w') as log:
            subprocess.run([t.sdk/'judas_model_import_cli','--recipe',game/'Imports/performer.judasimport'],stdout=log,check=True,env=t.env,timeout=90)
        play(t,game,t.out,name,'ACTION strike 1 20 23\n',840)
        path=t.out/name/'log'
        try:
            r=evaluate(path)
        except AssertionError:
            r=dict(outcome='rejected')
        def rows(k):
            return [json.loads(l.split(' ',2)[2]) for l in path.read_text().splitlines() if l.startswith('JS: '+k+' ')]
        support=rows('support')
        rise=rows('rise')
        r.update(angle=angle,kick=kick,palmY=[p['y'] for p in support[48][3:5]] if len(support)>48 else [],
                 loads=[sum(p[j] for p in rise[50:65])*4 for j in (5,6)] if len(rise)>=65 and not rows('release') else [])
        print(name,r['outcome'],r.get('release'),r['palmY'],r['loads'],flush=True)
        with (t.out/'results.jsonl').open('a') as f:f.write(json.dumps(r)+'\n')

if __name__=='__main__':
    engine,sdk=[Path(x).resolve() for x in sys.argv[1:3]]
    t=Trial(engine,sdk,ROOT/'out/p6-elbow')
    game=t.out/'game'
    subprocess.run([sys.executable,'-B',t.lab/'generate.py',game,'fall'],env=t.env,check=True)
    t.source=(game/'Sources/performer.gltf').read_text()
    run(t,60,[0,30,60,90,120,-20])
    for kick in (58,62,56,64):
        run(t,kick,[0,30])

"""Resolve typed feedback channels at authoring time, never evaluate source text."""
import math

CATALOG = {
    "Hinge": ({"tilt":("rad",0),"angularRate":("rad/s",1),"sinTilt":("ratio",2),"offset":("m",3)},
              {"torqueZ":("N m",6,0)}),
    "Lane": ({"error":("m",0),"velocity":("m/s",1),"position":("m",2),"goal":("m",3)},
             {"accelerationX":("m/s2",4,0)}),
}
SCALES=(1.,.5,2.)



def resolve(spec, sensors, actuators):
    if spec['schema']!=1 or len(spec['inputs'])!=2:
        raise ValueError('expected two inputs, schema 1')
    out=spec['output']
    name=out['target']
    if name not in actuators or actuators[name][0]!=out['unit']:
        raise ValueError('unknown actuator or wrong units')
    if type(out['limit']) not in (int,float) or not 0<out['limit']<=actuators[name][1]:
        raise ValueError('invalid actuator limit')
    result=[]
    for channel in spec['inputs']:
        key=channel['source']
        if key not in sensors or channel['unit']!=sensors[key][0]:
            raise ValueError('unknown sensor or wrong units')
        scale=channel['scale']
        if type(scale) not in (int,float) or not 0<scale<=10:
            raise ValueError('invalid scale')
        result.append([sensors[key][1],scale])
    if result[0][0]==result[1][0]:
        raise ValueError('duplicate channels')
    return result,[actuators[name][2],out['limit']]


def fit(rows):
    # Fit tanh pre-activations to unsaturated demonstrations by least squares.
    samples=[(r[2],r[3],math.atanh(r[4])) for trial in rows for r in trial if abs(r[4])<.99]
    xx=sum(x*x for x,y,z in samples)
    yy=sum(y*y for x,y,z in samples)
    xy=sum(x*y for x,y,z in samples)
    xz=sum(x*z for x,y,z in samples)
    yz=sum(y*z for x,y,z in samples)
    det=xx*yy-xy*xy
    if not det>1e-8:
        raise ValueError('unidentifiable feedback')
    w=[(xz*yy-yz*xy)/det,(yz*xx-xz*xy)/det]
    if not all(math.isfinite(x) and abs(x)<50 for x in w):
        raise ValueError('unsafe gains')
    return w

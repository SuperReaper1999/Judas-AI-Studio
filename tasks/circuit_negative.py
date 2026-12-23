"""Offline negative controls against a recorded real SDK lap."""
import copy
from circuit_eval import *

def check(root):
    d=json.loads((root/'train-0-0.json').read_text())
    def valid(rows):
        return assess(rows,*TRAIN[0],'nominal')['complete']
    assert valid(d)
    assert not valid([d[0]]*20)
    assert not valid(d[:5]+d[-20:])
    assert not valid(d[:-20])
    changed=copy.deepcopy(d)
    changed[-1][6]=1
    assert not valid(changed)
    for case in REFUSED:
        m=TEST[0]
        rows=json.loads((root/f'{case}-0-fit.json').read_text())
        assert assess(rows,*m,case)['refusal']
        rows[-1][3]=1
        assert not assess(rows,*m,case)['refusal']
    assert assess(d,*TRAIN[0],'wall')['collision']
    print('Scorer rejects parked, shortcut, unfinished, throttle at rest, moving refusal and blocked crossing')

if __name__=='__main__':
    check(Path(sys.argv[1]))

"""Check combined live logic beside the fitted face-down effort policy."""
import json
import random
import sys
from pathlib import Path
from recovery import ROOT, Trial
from recovery_checks import read_model
from recovery_shoulder import safe
from recovery_gate import guarded, fit_gate

if __name__=='__main__':
    t=Trial(*[Path(x).resolve() for x in sys.argv[1:3]],ROOT/'out/p6-nominal')
    policy=read_model(ROOT/'evidence/p6/policy.json',t.lab/'lab.js')
    threshold=fit_gate(ROOT/'evidence/p6b/calibration.jsonl')
    t.original=safe(t.original)
    for i in range(100):
        dy=random.Random(45000+i).uniform(.00001,.012)
        t.run(f'final-{i}',1.35,policy,dy=dy,transform=lambda code:guarded(code,threshold))
    records=list(map(json.loads,(t.out/'episodes.jsonl').read_text().splitlines()))
    assert len({r['scene'] for r in records})==100
    assert sum(r['success'] for r in records)>=95
    assert max(r['maxStep'] for r in records)<.06

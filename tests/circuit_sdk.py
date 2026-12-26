"""Replay one locked Studio Circuit layout from a packaged, possibly read-only SDK."""
from pathlib import Path
import json
import subprocess
import sys

root = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(root/'tasks'))
from circuit_eval import Bench, TEST, assess
from circuit_package import qualify


def main(sdk, name):
    if not name or Path(name).name != name or name in ('.', '..'):
        raise ValueError('Supply a new folder name under out/')
    verify = [sys.executable, '-B', sdk/'tools/package_sdk.py', 'verify', sdk]
    subprocess.run(verify, check=True)
    bench = Bench(sdk, sdk, name)
    laps = (root/'evidence/p7/laps.jsonl').read_text().splitlines()
    locked, = [lap for lap in map(json.loads, laps) if lap['name'] == 'nominal-49-fit']
    layout = TEST[49]
    assert list(layout) == locked['map'] and locked['complete']
    (bench.out/'locked.json').write_text(json.dumps(locked['profile']))
    for case in ('wheel', 'nominal'):
        bench.create(*layout, locked['profile'], case)
        data = bench.play(case+'-49-fit')
        outcome = assess(data, *layout, case)
        print(case, outcome, flush=True)
        assert outcome['complete' if case == 'nominal' else 'refusal']
    # Compare the relocated native game to this SDK's direct player, not an older build.
    qualify(bench, bench.out)
    subprocess.run(verify, check=True)


if __name__ == '__main__':
    main(Path(sys.argv[1]).resolve(), sys.argv[2])

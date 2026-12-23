"""Accept only the reviewed P2 gain pair at build time."""
import json


def select(checkpoint):
    try:
        if checkpoint.stat().st_size <= 8192:
            data = json.loads(checkpoint.read_text())
            pair = data['policies']['search43']
            version = data.get('version', 1)
            if (type(version) is int and version == 1 and data['winner'] == 'search43'
                    and pair == [1.5221409645587074, 1.083248672061169]):
                return pair + ['search43-v1']
    except (OSError, ValueError, TypeError, KeyError, RecursionError):
        pass
    return [4, 2, 'authored']

"""Stage Studio and public ABI attribution beside the schema-1 manifest."""
from pathlib import Path
import sys
import tempfile

ROOT = Path(__file__).resolve().parents[1]


def install(sdk, bundle):
    sources = {'LICENSE': ROOT/'LICENSE', 'NOTICE': ROOT/'NOTICE',
               'JUDAS-MIT.txt': sdk/'LICENSE'}
    for name, src in sources.items():
        data = src.read_bytes()
        if not data.strip():
            raise ValueError(f'Empty licence material: {src}')
        with tempfile.TemporaryDirectory(dir=bundle) as tmp:
            staged = Path(tmp)/name
            staged.write_bytes(data)
            staged.replace(bundle/name)


if __name__ == '__main__':
    install(Path(sys.argv[1]), Path(sys.argv[2]))

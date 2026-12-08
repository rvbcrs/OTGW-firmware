"""Stage the local S2 web filesystem without altering readable source assets."""
import gzip
import shutil
from pathlib import Path


def stageCompactWebAssets(source, destination):
    source, destination = Path(source), Path(destination)
    if destination.exists():
        shutil.rmtree(destination)
    destination.mkdir(parents=True)
    for path in source.rglob('*'):
        if not path.is_file() or 'pic16f88' in path.relative_to(source).parts:
            continue
        relative = path.relative_to(source)
        content = path.read_bytes()
        if path.suffix in ('.html', '.js', '.css', '.json', '.svg'):
            content = gzip.compress(content, compresslevel=9, mtime=0)
            relative = Path(str(relative) + '.gz')
        target = destination / relative
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_bytes(content)
    return destination


# PlatformIO pre-script; importing the helper in build.py/tests is side-effect free.
try:
    Import('env')
except NameError:
    pass
else:
    root = Path(env.subst('$PROJECT_DIR'))
    assets = stageCompactWebAssets(root / 'src/OTGW-firmware/data',
                                  root / '.tmp/s2-ota-assets')
    env.Replace(PROJECT_DATA_DIR=str(assets))

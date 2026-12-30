"""Build the private owner application from tracked files in a single Git commit."""
from pathlib import Path
import argparse
import hashlib
import json
import os
import subprocess
import zipfile

ROOT = Path(__file__).resolve().parents[2]
ASSETS = set("""BUILD-LEDGER.md autocare-catalog.json dashboard.html listings.json
municipal-review.json owner-icon-v1.png pages.json partners.json performance-history.json
research-recovery-summary.json""".split())


def include(name):
    path = Path(name)
    if name == 'hosting-config.mjs':
        return True
    if path.parent == Path('traffic'):
        return path.name in ASSETS or (path.suffix == '.mjs' and not name.endswith('.test.mjs'))
    return path.parent == Path('traffic/municipal_sync') and (
        path.name == 'expansion_api_sources.json' or
        (path.suffix == '.py' and not path.name.startswith('test_')))


def build(folder):
    folder = folder.resolve()
    if folder.is_relative_to(ROOT) or 'public_html' in folder.parts:
        raise ValueError('Use a private destination outside the source and web roots')
    folder.mkdir(mode=0o700, parents=True, exist_ok=True)

    def git(*args):
        return subprocess.check_output(['git', *args], cwd=ROOT)

    rev = git('rev-parse', 'HEAD').decode().strip()
    names = git('ls-tree', '-r', '--name-only', rev).decode().splitlines()
    files = {n: git('show', rev + ':' + n) for n in names if include(n)}
    required = {'traffic/' + n for n in ASSETS} | {
        'hosting-config.mjs', 'traffic/server.mjs', 'traffic/municipal_sync/run_municipal_sync.py'}
    if required - files.keys():
        raise ValueError('Missing required owner files')
    files['package.json'] = json.dumps(dict(name='nextnearby-owner',private=True,
        version='1.0.0',type='module',engines={'node':'22.x'},scripts={'start':'node server.js'},
        revision=rev)).encode()
    files['server.js'] = b"""process.env.NN_PUBLIC_ORIGIN ||= 'https://explorenextnearby.com';
process.env.NN_OWNER_ORIGIN ||= 'https://owner.explorenextnearby.com';
await import('./traffic/server.mjs');
"""
    target = folder / ('NextNearby-owner-' + rev[:8] + '.zip')
    with target.open('xb') as out:
        os.fchmod(out.fileno(), 0o600)
        with zipfile.ZipFile(out, 'w') as z:
            for name, content in sorted(files.items()):
                entry = zipfile.ZipInfo(name)
                entry.external_attr = 0o100644 << 16
                z.writestr(entry, content, compress_type=zipfile.ZIP_DEFLATED)
    with zipfile.ZipFile(target) as z:
        if set(z.namelist()) != files.keys() or any(z.read(k) != v for k,v in files.items()):
            raise ValueError('Archive verification failed')
    print(hashlib.sha256(target.read_bytes()).hexdigest(), target)


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('destination', type=Path)
    build(parser.parse_args().destination)

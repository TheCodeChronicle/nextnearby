"""Offline restore drill for the two Hostinger public archives. Never writes to the web root."""
from pathlib import Path
from zipfile import ZipFile
from tempfile import TemporaryDirectory
from hashlib import sha256
from xml.etree import ElementTree
from urllib.parse import urlsplit, unquote
import sys
from www_release import build, www


def restore(archive, root):
    with ZipFile(archive) as source:
        for entry in source.infolist():
            path = root / entry.filename
            if not path.resolve().is_relative_to(root) or path.exists():
                raise ValueError(entry.filename)
            if entry.is_dir():
                path.mkdir(parents=True)
                continue
            path.parent.mkdir(parents=True, exist_ok=True)
            data = source.read(entry)
            path.write_bytes(data)
            if sha256(path.read_bytes()).digest() != sha256(data).digest():
                raise ValueError(entry.filename)
        print(archive.name, len(source.infolist()), sha256(archive.read_bytes()).hexdigest())


def check(original, overlay):
    with TemporaryDirectory() as temp:
        root = Path(temp).resolve()
        public = root / 'site'
        release = public / 'NNwww32'
        restore(original, public)
        restore(overlay, release)
        rebuilt = root / 'rebuilt.zip'
        build(original, rebuilt)
        with ZipFile(rebuilt) as expected:
            files = {p.relative_to(release).as_posix() for p in release.rglob('*') if p.is_file()}
            if files != set(expected.namelist()):
                raise ValueError('Unexpected release contents')
            for name in files:
                if expected.read(name) != (release / name).read_bytes():
                    raise ValueError(name)
        urls = ElementTree.parse(release / 'sitemap.xml').findall('./{*}url/{*}loc')
        for node in urls:
            path = release / unquote(urlsplit(node.text).path).lstrip('/')
            if path.is_dir():
                path = path / 'index.html'
            if not node.text.startswith(www + '/') or not path.resolve().is_relative_to(release) or not path.is_file():
                raise ValueError(node.text)
        print(len(urls), 'sitemap routes restored. Release rebuild identical.')


if __name__ == '__main__':
    check(*map(Path, sys.argv[1:]))

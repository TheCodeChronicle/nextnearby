"""Build the www overlay from a validated, public-only Hostinger release."""
from pathlib import Path
from zipfile import ZipInfo, ZipFile, ZIP_DEFLATED
from xml.etree import ElementTree
import re, sys, json
from urllib.parse import urlsplit, unquote

base = Path(__file__).parent
apex = 'https://explorenextnearby.com'
www = 'https://www.explorenextnearby.com'

def build(source, destination):
    css = (base / 'desktop.css').read_bytes()
    with ZipFile(source) as src, ZipFile(destination,'w',ZIP_DEFLATED) as out:
        def publish(name, data):
            entry = ZipInfo(name)
            entry.external_attr = 0o100644 << 16
            out.writestr(entry, data, compress_type=ZIP_DEFLATED)
        urls = [node.text for node in ElementTree.fromstring(src.read('sitemap.xml')).findall('./{*}url/{*}loc')]
        report = json.loads(src.read('seo-health.json'))
        assert report['host']==apex and len(set(urls))==len(urls)==report['total']
        pages = {}
        for name in src.namelist():
            if not (name.endswith('.html') or name in ('sitemap.xml','robots.txt','seo-health.json')):
                continue
            assert not name.startswith('/') and '..' not in Path(name).parts
            data = src.read(name).replace(apex.encode(),www.encode())
            if name=='index.html':
                def town_link(match):
                    town = match[1].decode()
                    if f'businesses/locations/{town}/index.html' in src.NameToInfo:
                        return match[0]
                    if b'id="businesses"' not in src.read(f'{town}/index.html'):
                        raise ValueError(f'Missing business section for {town}')
                    return f'href="/{town}/#businesses"'.encode()
                data = re.sub(rb'href="/businesses/locations/([a-z0-9-]+)/"', town_link, data)
                assert data.count(b'</head>')==1
                data=data.replace(b'</head>',b'<link rel="stylesheet" href="/desktop-www.css"></head>')
            if name.endswith('.html'):
                pages[name]=re.findall(rb'<link rel="canonical" href="([^"]+)"',data)
            publish(name,data)
        publish("desktop-www.css",css)
        errors=[]
        for url in urls:
            path=unquote(urlsplit(url).path).lstrip('/')
            name=path if path in pages else path.rstrip('/')+('/' if path else '')+'index.html'
            if not url.startswith(apex+'/') or pages.get(name)!=[url.replace(apex,www).encode()]:
                errors.append((url,name,pages.get(name)))
        print(len(urls),'URLs',len(pages),'pages',len(errors),'mismatches',errors[:2])
        assert not errors
if __name__=='__main__':
    build(*sys.argv[1:])

"""Compare deployed public routes to the exact www package without recording visits."""
from concurrent.futures import ThreadPoolExecutor
from zipfile import ZipFile
import subprocess, sys
from xml.etree import ElementTree
from urllib.parse import urlsplit, unquote
base='https://www.explorenextnearby.com/'
old='https://explorenextnearby.com/'
archive=ZipFile(sys.argv[1])
paths=[urlsplit(x.text).path[1:] for x in ElementTree.fromstring(archive.read('sitemap.xml')).findall('./{*}url/{*}loc')]
def check(path):
    name=unquote(path)+('index.html' if not path or path.endswith('/') else '')
    content=subprocess.check_output(['curl','-fsS','--max-time','25',base+path])
    if content!=archive.read(name):
        print('Mismatch',path,len(content),len(archive.read(name)))
        return False
    return True
samples=['','apex/','raleigh/','desktop-www.css','sitemap.xml','robots.txt','seo-health.json']
for prefix in ['es/','businesses/','developments/','counties/','regions/','business/','development/']:
    samples.extend([x for x in paths if x.startswith(prefix)][:2])
samples=list(dict.fromkeys(samples+paths[::400]))
with ThreadPoolExecutor(3) as pool:
    results=list(pool.map(check,samples))
print(sum(results),'of',len(samples),'live files match')
assert all(results)
for path,expected in [('',''),('apex/?from=local','apex/?from=local'),('docs/raleigh/','raleigh/'),('docs/','')]:
    response=subprocess.check_output(['curl','-sS','-o','/dev/null','-w','%{http_code} %{redirect_url}',old+path],text=True)
    print(response)
    assert response==sys.argv[2]+' '+base+expected

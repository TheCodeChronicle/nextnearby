"""Package only approved public directories for the isolated traffic service."""
import json
from pathlib import Path
from urllib.parse import urlsplit

root = Path(__file__).resolve().parents[1]
def read(name):
    return json.loads((root/name).read_text())

def generate():
    towns = read('traffic/partners.json')['towns']
    rows = read('docs/source-health/status.json')['sources']
    areas = {town['name']:town for town in (read('towns/'+slug+'.json') for slug in towns)}
    refs = []
    for r in rows:
        if r['status'] != 'not_connected' or r['area'] not in areas:
            continue
        town = areas[r['area']]
        field = 'map_page' if r['source']=='Development map' else 'agenda_center'
        url = town.get('display',{}).get(field)
        if not url:
            continue
        parts = urlsplit(url)
        # Pinehurst denied access during the December source review.
        if parts.hostname in ('www.vopnc.org','vopnc.org','www.durhamnc.gov','durhamnc.gov'):
            continue
        if parts.scheme!='https' or parts.hostname.removeprefix('www.') != urlsplit(town['base']).hostname.removeprefix('www.') or parts.username or parts.port or parts.path.lower().endswith('.pdf'):
            continue
        refs.append(dict(area=r['area'],source=r['source'],url=url))
    return dict(towns=list(towns),counties=[x.lower().replace(' ','-') for x in read('nc-municipalities.json')['counties']],
                regions=[x['id'] for x in read('regions.json')['regions'] if x['status']=='active'],refs=refs)

if __name__=='__main__':
    (root/'traffic/autocare-catalog.json').write_text(json.dumps(generate(),indent=2)+'\n')

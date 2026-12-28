"""County permit application counts only. Never attribute records by postal city."""
from datetime import date, datetime, timedelta
from urllib.parse import urlencode
from zoneinfo import ZoneInfo
import json
from municipal_check import checked

LAYER='https://gis.co.cumberland.nc.us/server/rest/services/Planning/Permits/MapServer/1'
SCOPE='https://www.cumberlandcountync.gov/departments/planning-group/planning-and-inspections/about-us'
TOWNS=('Eastover','Falcon','Godwin','Hope Mills','Linden','Spring Lake','Stedman','Wade')

def query(today):
    start=today-timedelta(days=365)
    return LAYER+'/query?'+urlencode(dict(
        where=f"APPLYDATE >= DATE '{start}' AND APPLYDATE < DATE '{today}'",
        groupByFieldsForStatistics='JURISDICTION',
        outStatistics=json.dumps([dict(statisticType='count',onStatisticField='OBJECTID',outStatisticFieldName='applications')]),
        returnGeometry='false',f='json'))

def aggregate(data):
    if 'error' in data or data.get('exceededTransferLimit') or not isinstance(data.get('features'),list):
        raise ValueError('Missing or partial result')
    totals={}
    seen=set()
    for feature in data['features']:
        row={k.lower():v for k,v in feature['attributes'].items()}
        name=row['jurisdiction']
        count=row['applications']
        if name in seen or type(count)!=int or count<0:raise ValueError('Invalid result group')
        seen.add(name)
        normalized=' '.join((name or '').lower().split()).removeprefix('town of ')
        for town in TOWNS:
            if normalized==town.lower() and count:
                totals[town]=totals.get(town,0)+count
    return totals

def get_json(url):
    raw,_=checked(url,250000)
    if len(raw)>=250000:raise ValueError('Response too large')
    data=json.loads(raw)
    if data.get('error'):raise ValueError('Provider declined query')
    return data

if __name__=='__main__':
    data=get_json(query(datetime.now(ZoneInfo('America/New_York')).date()))
    print('County reporting groups',len(data['features']),'matched application counts',aggregate(data))

def refresh(today,old,fetch=get_json):
    try:
        counts=aggregate(fetch(query(today)))
        if not counts:
            return {**old,'checked':today.isoformat(),'coverage':'empty_source'}
        return {'checked':today.isoformat(),'last_success':today.isoformat(),
                'start':(today-timedelta(days=365)).isoformat(),
                'end':(today-timedelta(days=1)).isoformat(),'counts':counts,'coverage':'available'}
    except Exception as err:
        print('Cumberland permit summary unavailable',type(err).__name__)
        return {**old,'checked':today.isoformat(),'coverage':'source_error'}

def covers(report,town,today):
    n=report.get('counts',{}).get(town)
    return (town in TOWNS and type(n)==int and n>0 and report.get('coverage')=='available'
            and report.get('checked')==report.get('last_success')==today.isoformat())

def page(report,css):
    from html import escape
    rows=''
    for town in TOWNS:
        count=report.get('counts',{}).get(town)
        value=f'{count:,}' if type(count)==int and count>0 else '—'
        rows+=f'<li><a href="/{town.lower().replace(" ","-")}/">{town}</a><strong>{value}</strong></li>'
    window=(escape(report['start'])+' – '+escape(report['end'])) if report.get('last_success') else '—'
    alert='' if report['coverage']=='available' else '<p role="status">Current data unavailable. Previous figures, if any, are shown below. <span lang="es">Datos actuales no disponibles.</span></p>'
    return f"""<!doctype html><html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>Cumberland County permit applications by town | NextNearby</title>
<meta name="description" content="Explore county permit application totals for eight Cumberland County towns by reported jurisdiction.">
<style>{css}
.wrap{{max-width:760px}}.permits{{padding:0;list-style:none}}.permits li{{display:flex;justify-content:space-between;padding:14px 0;border-bottom:1px solid #8197ad66}}.permits strong{{font-variant-numeric:tabular-nums}}
</style></head><body><div class="wrap"><header><a href="/">NextNearby</a> · <a href="/counties/">All counties</a><h1>Permit applications by town</h1><p>{window}</p>{alert}</header>
<main><p>Applications recorded by Cumberland County over 365 days, grouped by the county’s jurisdiction field. One project may need several permits. These figures do not establish approval, construction or opening dates. A dash means no matching count was available.</p>
<details lang="es"><summary>Solicitudes de permisos por municipio</summary><p>El condado de Cumberland clasifica las solicitudes por jurisdicción durante 365 días. Un proyecto puede requerir varios permisos. Las cifras no confirman aprobaciones, obras ni aperturas. Una raya indica que no hay una cifra disponible.</p></details>
<ul class="permits">{rows}</ul><p>Last successful check · {escape(report.get('last_success','—'))}</p>
<p><a href="{LAYER}">County permit data</a> · <a href="{SCOPE}">Service area</a> · <a href="/source-health/">Source coverage</a></p></main></div></body></html>"""

def publish(root,today,css):
    cache=root/'data/county-leads/cumberland.json'
    target=root/'docs/county-leads/cumberland/index.html'
    old=json.loads(cache.read_text()) if cache.exists() else {}
    report=refresh(today,old)
    report["projects"]={}
    cache.parent.mkdir(exist_ok=True,parents=True)
    target.parent.mkdir(exist_ok=True,parents=True)
    target.write_text(page(report,css))
    cache.write_text(json.dumps(report,indent=2,sort_keys=True)+'\n')
    print('Cumberland jurisdiction summary',report['coverage'],sum(covers(report,t,today) for t in TOWNS))

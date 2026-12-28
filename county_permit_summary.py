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

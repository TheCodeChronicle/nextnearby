"""Check exact public case identifiers, report date pairs only and never edit records."""
from datetime import date,datetime,timezone
from urllib.parse import urlencode
from county_permit_summary import get_json

def day(value):
    if type(value) in (int,float):return datetime.fromtimestamp(value/1000,timezone.utc).date().isoformat()
    return date.fromisoformat(value[:10]).isoformat() if value else None

def check(label,url,ident,keys,fields,portal=False):
    try:
        where=ident+' IN ('+', '.join("'"+k+"'" for k in keys)+')'
        names=','.join([ident,*fields])
        params=dict(where=where,select=names,limit=30) if portal else dict(where=where,outFields=names,returnGeometry='false',f='json')
        data=get_json(url+'?'+urlencode(params))
        if data.get('exceededTransferLimit'):raise ValueError('Truncated')
        rows=data['results'] if portal else [x['attributes'] for x in data['features']]
        for key in keys:
            matches=[r for r in rows if r.get(ident)==key]
            print(label,key,len(matches),[[day(r[f]) for f in fields] for r in matches[:3]])
    except Exception as exc:
        print(label,'not verified',type(exc).__name__,getattr(exc,'code',None))

if __name__=='__main__':
    check('Cary','https://data.townofcary.org/api/explore/v2.1/catalog/datasets/developments/records','applicationnumber',['22-DP-7716'],['applicationdate','actiondate'],True)
    check('Raleigh','https://services.arcgis.com/v400IkDOw1ad7Yad/ArcGIS/rest/services/Development_Plans/FeatureServer/0/query','plan_number',['ASR-0059-2021','SUB-0007-2022','ASR-0026-2022'],['submitted','approved'])
    check('Clayton','https://services2.arcgis.com/3BS2TRsNO0kjX2cV/arcgis/rest/services/Development_Projects_view/FeatureServer/0/query','Permit_ID',['2024-114-SP_CD','2022-195-CZM','2023-195-CZM'],['Submittal_Date','Approved_Date'])
    check('Wake','https://services1.arcgis.com/a7CWfuGP5ZnLYE7I/arcgis/rest/services/BuildingPermits/FeatureServer/0/query','PERMIT_NUMBER',['CBPR-173805-2026'],['ISSUE_DATE','FINALED_DATE'])

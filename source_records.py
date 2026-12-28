"""Link readers to municipal data when the feed has no individual document link."""
import re
from urllib.parse import urlencode
import apexmap, carymap, claytonmap, durhammap, garnermap, hollymap, rolesvillemap
import wakeforest, wendellmap, zebulonmap

LAYERS = {
    ("Apex","fid"): (apexmap.LAYER,"FID,Name,Status"),
    ("Clayton","oid"): (claytonmap.LAYER,"OBJECTID,Development_Name,Permit_ID,Status,Submittal_Date,Approved_Date"),
    ("Durham","case"): (durhammap.LAYER,"OBJECTID,A_NUMBER,A_PROJECT_NAME,AppType,A_STATUS_DATE"),
    ("Garner","oid"): (garnermap.LAYER,"OBJECTID,Proj_Name,CaseNumber,Phase"),
    ("Rolesville","oid"): (rolesvillemap.LAYER,"OBJECTID,DevName,Case_,Zoning"),
    ("Wendell","oid"): (wendellmap.LAYER,"OBJECTID,PROJECT_NAME"),
    ("Zebulon","dev"): (zebulonmap.BASE+"/Development/FeatureServer/0","FID,Project,Status"),
    ("Wake Forest","ad"): (wakeforest.BASE+"/Active_Developments_2026/FeatureServer/0","OBJECTID,development_name,case_number,status"),
    ("Wake Forest","uc"): (wakeforest.BASE+"/Under_Construction/FeatureServer/0","OBJECTID,development_name,Project_Status"),
    ("Holly Springs","anx"): (hollymap.BASE+"/4","OBJECTID,Location,Annexation"),
    ("Holly Springs","pn"): (hollymap.BASE+"/0","OBJECTID,Name,Project_Number,Status"),
}


def link(town, record):
    key = str(record.get("key") or "")
    prefix, _, value = key.partition(":")
    if record.get("link") or record.get("manual_review") or not value:
        return None
    number = str(record.get("number") or "")
    if town == "Cary" and prefix == "rz" and re.fullmatch(r"\d{2}-REZ-\d+",number,re.I):
        return carymap.BASE+"/rezonings/records?"+urlencode({
            "where":f'applicationnumber="{number}"',"select":"applicationnumber,applicationname,status,actiondate","limit":1})
    if (town,prefix) not in LAYERS or type(record.get("id")) is not int:
        return None
    layer,fields = LAYERS[town,prefix]
    query = {"objectIds":record["id"], "returnGeometry":"false", "outFields":fields,"f":"html"}
    if town=="Durham" and re.fullmatch("[A-Za-z0-9-]+",number):
        query["where"]=f"A_NUMBER='{number}'"
    return layer+"/query?"+urlencode(query)


def action_context(town, record):
    """Explain only the precise record and milestone versions reviewed."""
    dates = record.get("dates") or {}
    context = {
        ('Cary', 'an:22-dp-7716', '22-DP-7716', '2025-07-11', '2023-09-12', None):
            ('The Cary plan index listed case 22-DP-7716 in review on December 27, 2026. The application and approval fields may describe different versions.',
             'https://sitesubplans.townofcary.org/'),
        ('Wendell', 'permit:wake:cbpr-173805-2026', 'CBPR-173805-2026', '2026-06-17', '2026-07-07', '2026-06-24'):
            ('Wake County reports a June 24 final date before the July 7 issue date. Neither date confirms a business opening.',
             'https://services1.arcgis.com/a7CWfuGP5ZnLYE7I/arcgis/rest/services/BuildingPermits/FeatureServer/0/query?where=PERMIT_NUMBER%3D%27CBPR-173805-2026%27&outFields=PERMIT_NUMBER%2CAPPLICATION_DATE%2CISSUE_DATE%2CFINALED_DATE%2CPERMIT_STATUS&returnGeometry=false&f=html'),
        ('Raleigh', 'pl:sub-0007-2022', 'SUB-0007-2022', '2025-08-12', '2023-03-09', None):
            ('The plan drawing dated September 20, 2022 predates the 2025 proposal field. A drawing date cannot establish a filing date.',
             'https://cityofraleigh0drupal.blob.core.usgovcloudapi.net/drupal-prod/COR15/SUB-0007-2022.pdf#page=3'),
        ('Clayton', 'oid:55', '2024-114-SP_CD', '2024-10-04', '2024-08-21', None):
            ('Clayton lists site plan 2024-114-SP_CD for the expansion at 195 Springbrook Ave. The reported approval predates the submission. The original filing is unconfirmed.',
             'https://services2.arcgis.com/3BS2TRsNO0kjX2cV/arcgis/rest/services/Development_Projects_view/FeatureServer/0/query?objectIds=55&returnGeometry=false&outFields=OBJECTID%2CDevelopment_Name%2CPermit_ID%2CStatus%2CSubmittal_Date%2CApproved_Date&f=html'),
        ('Clayton', 'oid:151', '2022-195-CZM', '2025-11-05', '2024-03-18', None):
            ('Clayton lists zoning case 2022-195-CZM. The later subdivision application 2026-130-SC_CD is a separate record. Its dates cannot establish the original zoning timeline.',
             'https://services2.arcgis.com/3BS2TRsNO0kjX2cV/arcgis/rest/services/Development_Projects_view/FeatureServer/0/query?objectIds=151&returnGeometry=false&outFields=OBJECTID%2CDevelopment_Name%2CPermit_ID%2CStatus%2CSubmittal_Date%2CApproved_Date&f=html'),
    }
    identity = (town, record.get("key"), record.get("number"), dates.get("proposed"),
                dates.get("approved"), dates.get("completed"))
    if identity in context:
        return context[identity]
    if town != "Raleigh":
        return None
    dates = record.get("dates") or {}
    key = (record.get("number"), dates.get("proposed"), dates.get("approved"))
    actions = {
        ("ASR-0026-2022", "2025-08-06", "2022-10-26"):
            "Raleigh approved a revision on January 2, 2026. The original approval and later filing are separate events. The initial filing date remains unconfirmed.",
        ("ASR-0059-2021", "2025-08-01", "2022-04-14"):
            "Raleigh signed the approval on April 14, 2022. The 2025 GIS date cannot establish the original submission date.",
    }
    if key in actions:
        return (actions[key], "https://cityofraleigh0drupal.blob.core.usgovcloudapi.net/drupal-prod/COR15/" + key[0] + "_AA.pdf")


def date_evidence(town, record):
    """Keep the plan link alongside the evidence used for dates."""
    if (town == "Apex" and record.get("id") == 574 and record.get("name") == "Ashburn"
            and (record.get("dates") or {}).get("proposed") == "2024-06-03"):
        return "https://www.apexnc.org/DocumentCenter/View/405/Apex-Development-Report-PDF#page=7"
    return None


def conflict_pairs(record, placeholder=None):
    """Return the reported, adjacent out-of-order dates, not inferred corrections."""
    dates = record.get("dates") or {}
    known = [(key, dates[key]) for key in ("proposed", "approved", "construction_start", "completed")
             if isinstance(dates.get(key), str) and dates[key] != placeholder and re.fullmatch(r"\d{4}-\d{2}-\d{2}", dates[key])]
    return [{"earlier_field": left[0], "earlier_date": left[1], "later_field": right[0], "later_date": right[1]}
            for left, right in zip(known, known[1:]) if left[1] > right[1]]


def reversed_dates(record, placeholder=None):
    dates = record.get("dates") or {}
    sequence = [dates[k] for k in ("proposed","approved","construction_start","completed")
                if dates.get(k) and dates[k] != placeholder]
    return sequence != sorted(sequence)


def public_url(town, record):
    """Keep direct HTTPS evidence. Use official feature records for legacy HTTP links."""
    original = record.get("link")
    if isinstance(original,str) and original.startswith("https://"):
        return original
    if town == "Chapel Hill" and type(record.get("id")) is int and str(record.get("key","")).startswith("pid:"):
        from chapelhillmap import LAYER
        return LAYER+"/query?"+urlencode({"where":"ProjectID="+str(record["id"]),
            "outFields":"ProjectID,ProjectName,ProjectOverallStatus","returnGeometry":"false","f":"html"})
    return link(town,dict(record,link=None))

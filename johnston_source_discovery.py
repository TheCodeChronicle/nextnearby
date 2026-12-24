"""Discover public layers in Clayton's official active-development web map.
No credentials, database writes, parcel-owner retrieval or publication.
"""
import json
from urllib.request import Request,build_opener,HTTPRedirectHandler
from urllib.parse import urlsplit

ITEM="https://www.arcgis.com/sharing/rest/content/items/4d585a0fcf50441db639a379c19d0c0b"
class NoRedirect(HTTPRedirectHandler):
    def redirect_request(self,*args,**kwargs):
        return None

def fetch(url):
    p=urlsplit(url)
    if p.scheme!="https" or p.hostname!="www.arcgis.com" or p.port not in (None,443) or p.username or p.password or p.fragment:
        raise ValueError("Unexpected discovery URL")
    with build_opener(NoRedirect()).open(Request(url,headers={"User-Agent":"NextNearby public map discovery/1.0"}),timeout=25) as r:
        raw=r.read(2000001)
    if len(raw)>2000000:
        raise ValueError("Oversized map response")
    data=json.loads(raw)
    if "error" in data:
        raise ValueError("Public map unavailable")
    return data

def discover(reader=fetch):
    meta=reader(ITEM+"?f=json")
    if meta.get("type")!="Web Map" or meta.get("access")!="public":
        raise ValueError("Expected public web map")
    data=reader(ITEM+"/data?f=json")
    layers=[]
    def visit(items,depth=0):
        if depth>8:
            raise ValueError("Unexpected group nesting")
        for item in items:
            if len(layers)>=200:
                raise ValueError("Layer limit exceeded")
            layers.append({k:item.get(k) for k in ("id","title","url","itemId","layerType")})
            visit(item.get("layers") or [],depth+1)
    visit(data.get("operationalLayers") or [])
    if not layers:
        raise ValueError("No operational layers")
    return {"map_title":meta.get("title"),"owner":meta.get("owner"),"layers":layers,"publication_allowed":False}

if __name__=="__main__":
    print(json.dumps(discover(),indent=2))

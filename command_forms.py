"""HTML form helpers for the local synthetic-data admin."""
from html import escape
from datetime import date
from decimal import Decimal, InvalidOperation

SCOPES={"town":"town","category":"category","featured_business":"town","county":"county","region":"region","exclusive_region":"region"}
STATES=("draft","scheduled","paused","cancelled")
KINDS=("percent","fixed","trial","complimentary","grandfathered")

def esc(x):return escape(str(x),quote=True)

def form(kind,raw,token,version):
    def field(key,label,typ="text",required=True,**attrs):
        val=raw.get(key,"")
        if val is None:val=""
        extra=" ".join(f'{esc(k)}="{esc(v)}"' for k,v in attrs.items())
        return f'<label>{esc(label)}<input name="{key}" type="{typ}" value="{esc(val)}" {"required" if required else ""} {extra}></label>'
    def select(key,label,options):
        opts="".join(f'<option value="{esc(v)}" {"selected" if raw.get(key)==v else ""}>{esc(v.replace("_"," ").title())}</option>' for v in options)
        return f'<label>{esc(label)}<select name="{key}">{opts}</select></label>'
    key="id" if kind=="campaign" else "code"
    readonly={"readonly":"readonly"} if version else {}
    if kind=="campaign":
        body=field(key,"Campaign ID",**readonly)+select("package","Sponsorship package",SCOPES)+field("target","Target slug")+field("sponsor","Sponsor name")+field("headline","Headline")+field("description","Description")+field("url","HTTPS website","url")
    else:
        body=field(key,"Offer code",**readonly)+select("kind","Offer type",KINDS)+select("plan","Membership tier",("plus","pro","business"))+field("value","Percentage or amount in cents (blank for free offers)","number",False,min=0,step=1)+field("benefit_days","Free access days (trial / complimentary only)","number",False,min=1,max=366)+select("existing_member_only","Existing members only",("false","true"))
    body+=field("start","Start date","date")+field("end","End date (or use duration)","date",False)+field("duration_days","Duration in days (or use end date)","number",False,min=1,max=3660)+select("state","Campaign / offer state",STATES)
    return f'<form method="post"><input type="hidden" name="token" value="{esc(token)}"><input type="hidden" name="action" value="{kind}"><input type="hidden" name="version" value="{version}"><input type="hidden" name="original" value="{esc(raw.get(key,"") if version else "")}"><div class="form-grid">{body}</div><p>Use either an end date or a duration, not both.</p><button>{"Save revision" if version else "Create test record"}</button></form>'

def parse(kind,fields,version):
    def get(key,default=""):
        vals=fields.get(key,[default])
        if len(vals)!=1:raise ValueError("Duplicate field")
        return vals[0]
    def number(key):
        value=get(key)
        return int(value) if value else None
    raw={k:get(k) for k in ("start","state")}
    raw.update(mode="test",end=get("end") or None,duration_days=number("duration_days"))
    key="id" if kind=="campaign" else "code"
    raw[key]=get(key)
    if version and raw[key]!=get("original"):raise ValueError("Record identity cannot change")
    if kind=="campaign":
        raw.update({k:get(k) for k in ("package","target","sponsor","headline","description","url")})
        raw.update(scope=SCOPES[raw["package"]],publish=False)
    elif kind=="offer":
        raw.update({k:get(k) for k in ("kind","plan")})
        raw.update(value=number("value"),benefit_days=number("benefit_days"),existing_member_only=get("existing_member_only")=="true",enabled_live=False)
    else:raise ValueError("Unknown kind")
    return raw

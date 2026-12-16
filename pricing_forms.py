"""Versioned test membership pricing forms."""
from html import escape
from decimal import Decimal,InvalidOperation
import json

def esc(x):return escape(str(x),quote=True)

def render(store,token):
    version,config=store.pricing()
    allowed=sorted({f for p in store.config["plans"] for f in p["features"]})
    blocks=[]
    for p in config["plans"]:
        key=p["id"]
        def field(name,label,value,step="1",readonly=False):
            return f'<label>{esc(label)}<input name="{key}_{name}" type="number" min="0" step="{step}" value="{esc(value)}" {"readonly" if readonly else ""}></label>'
        price=field("price","Monthly price (USD)",f'{p["monthly_cents"]/100:.2f}',"0.01",key=="explorer")
        limits="".join(field(k,label,p[k] if p[k] is not None else "") for k,label in (("saved_limit","Saved projects (blank = unlimited)"),("town_limit","Followed towns (blank = unlimited)")))
        choices="".join(f'<label><input type="checkbox" name="{key}_features" value="{esc(f)}" {"checked" if f in p["features"] else ""}>{esc(f.replace("_"," ").title())}</label>' for f in allowed)
        blocks.append(f'<article><h3>{esc(p["name"])}</h3><div class="form-grid">{price}{limits}</div><details><summary>Additional features at this tier</summary><div class="feature-checks">{choices}</div></details></article>')
    history=store.history("pricing","membership")
    return f'<section><h2>Membership pricing · v{version}</h2><p>Local proposed pricing only. Higher tiers inherit lower-tier features. Existing public access is unchanged.</p><form method="post"><input type="hidden" name="token" value="{esc(token)}"><input type="hidden" name="action" value="pricing"><input type="hidden" name="version" value="{version}">{"".join(blocks)}<button>Save test pricing</button></form><details><summary>Pricing audit history ({len(history)})</summary><pre>{esc(json.dumps(history,indent=2))}</pre></details></section>'

def parse(fields,config):
    def one(key):
        values=fields.get(key,[])
        if len(values)!=1:raise ValueError("Missing or duplicate field")
        return values[0]
    plans=[]
    for p in config["plans"]:
        key=p["id"]
        try:
            cents=Decimal(one(key+"_price"))*100
            if not cents.is_finite() or cents!=cents.to_integral_value() or not 0<=cents<=100000000:
                raise ValueError("Invalid price")
        except InvalidOperation as exc:
            raise ValueError("Invalid price") from exc
        plan={"id":key,"monthly_cents":int(cents),"features":fields.get(key+"_features",[])}
        for limit in ("saved_limit","town_limit"):
            val=one(key+"_"+limit)
            plan[limit]=int(val) if val else None
            if plan[limit] is not None and not 0<=plan[limit]<=1000000:
                raise ValueError("Invalid limit")
        plans.append(plan)
    return plans

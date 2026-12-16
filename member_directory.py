"""Local owner directory. All results are synthetic account previews."""
from contextlib import closing
from datetime import timedelta
from html import escape
from accounts import decode_member, resolve

SIZE=12
FILTERS={
    "role_filter":("Account type",("customer","partner")),
    "access_filter":("Access",("active","suspended")),
    "plan_filter":("Membership",("explorer","plus","pro","business")),
    "offer_filter":("Benefit",("with offer","expiring soon","expired","locked rate")),
}


def parse(one):
    filters={"query":one("query").strip()}
    if len(filters["query"])>100:
        raise ValueError("Search too long")
    for field,(_,choices) in FILTERS.items():
        value=one(field)
        if value and value not in choices:
            raise ValueError("Invalid directory filter")
        filters[field]=value
    page=int(one("offset"))
    if not 0<=page<=1000000:
        raise ValueError("Invalid directory page")
    return filters,page


def directory(store,auth,today,filters):
    config=store.pricing()[1]
    with closing(store.connect()) as db:
        records={name:(v,p) for name,v,p in db.execute(
            "SELECT id,version,payload FROM records WHERE kind='member'")}
    result=[]
    counts=dict(total=0,active=0,suspended=0,expiring=0)
    for name,(role,*_) in sorted(auth.accounts.items()):
        if role not in ("customer","partner"):
            continue
        stored=decode_member(records.get(name))
        v,d,features=resolve(stored,config,today)
        access="active" if d["active"] else "suspended"
        counts["total"]+=1
        counts[access]+=1
        benefits=set()
        if d["offer"]:
            benefits.add("with offer")
            if not d["until"]:
                benefits.add("locked rate")
            elif d["until"]<=(today+timedelta(days=7)).isoformat():
                benefits.add("expiring soon")
                counts["expiring"]+=1
        elif stored[1]["offer"]:
            benefits.add("expired")
        if any(filters.get(k) and filters[k]!=value for k,value in
               (("role_filter",role),("access_filter",access),("plan_filter",d["plan"]))):
            continue
        if filters.get("offer_filter") and filters["offer_filter"] not in benefits:
            continue
        if filters.get("query","").casefold() not in " ".join((name,d["campaign"],stored[1]["offer"])).casefold():
            continue
        result.append((name,role,v,d,features,benefits,stored[1]))
    return counts,result


def controls(store,auth,today,token,state):
    filters,page=state or ({},0)
    counts,rows=directory(store,auth,today,filters)
    page=min(page,max(0,(len(rows)-1)//SIZE))
    start=page*SIZE
    inputs=f'<input type="hidden" name="token" value="{escape(token)}">'
    hidden="".join(f'<input type="hidden" name="{k}" value="{escape(v)}">' for k,v in filters.items())
    search=f'''<h2>Test memberships</h2>
    <p>{counts['total']} accounts · {counts['active']} active · {counts['suspended']} suspended · {counts['expiring']} benefits ending today or within 7 days</p>
    <form method="post" action="/#members">{inputs}<input type="hidden" name="action" value="directory">
    <div class="form-grid"><label>Username, campaign or offer<input name="query" maxlength="100" value="{escape(filters.get('query',''))}"></label>'''
    for key,(label,choices) in FILTERS.items():
        search+=f'<label>{label}<select name="{key}"><option value="">All</option>'
        for value in choices:
            selected="selected" if value==filters.get(key) else ""
            search+=f'<option {selected} value="{value}">{value.title()}</option>'
        search+="</select></label>"
    search+='</div><button name="offset" value="0">Find accounts</button> <a style="color:#40d9b0" href="/#members">Clear filters</a>'
    if page:
        search+=f' <button name="offset" value="{page-1}">Previous</button>'
    if start+SIZE<len(rows):
        search+=f' <button name="offset" value="{page+1}">Next</button>'
    search+=f'</form><p>{len(rows)} matching · page {page+1}</p>'
    return '<section id="members">'+search,rows[start:start+SIZE],hidden+f'<input type="hidden" name="offset" value="{page}">' if filters else ""


def summary(data,features,benefits,raw):
    text=f'{data["plan"].title()} · ${data["cents"]/100:.2f} monthly preview · Billing disabled'
    if "expired" in benefits:
        text+=f' · {raw["offer"]} expired {raw["until"]}'
    elif "locked rate" in benefits:
        text+=" · Locked rate"
    elif data["until"]:
        text+=" · Benefit through "+data["until"]
    return "<p>"+escape(text)+"</p><p>"+escape(", ".join(features) or "Access suspended")+"</p>"


def history(store,name):
    events=store.history("member",name)
    lines=[]
    for event in reversed(events):
        before=event["before"] or {}
        after=event["after"]
        fields=["plan","active","offer","campaign","until","cents"]
        changes=[f"{k}: {before.get(k,'—')} → {after[k]}" for k in fields if before.get(k)!=after[k]]
        lines.append(f'<p><strong>v{event["version"]} · {escape(event["actor"])} · {escape(event["at"][:16])} UTC</strong><br>'+
                     "<br>".join(escape(s) for s in changes or ["No field changes"])+"</p>")
    return f"<details><summary>Account history ({len(events)})</summary>"+"".join(lines)+"</details>"

"""Read-only, owner-scoped timeline for synthetic portal events."""
from contextlib import closing
from datetime import date
from html import escape
import json

PAGE_SIZE = 20
KINDS = {"identity":"Account", "member":"Membership", "pricing":"Pricing",
         "offer":"Offer", "campaign":"Campaign", "proposal":"Partner request"}
FIELDS = {
    "member":"plan active offer until temporary cents campaign",
    "offer":"code plan kind state start end value benefit_days existing_member_only",
    "campaign":"sponsor headline description url state start end package scope target monthly_cents",
    "proposal":"partner campaign state headline description note base assignment",
    "pricing":"monthly_cents saved_limit town_limit features",
}
EVENTS = """
SELECT at,kind,id,actor,version,seq,before_json,after_json,NULL AS operation,NULL AS role
FROM audit UNION ALL
SELECT at,'identity',name,actor,version,seq,NULL,NULL,action,role FROM identity_events
"""


def parse(one):
    values={key:one(key).strip() for key in ("record","actor","kind","start","end")}
    if any(len(values[k])>160 for k in ("record","actor")):
        raise ValueError("Search too long")
    if values["kind"] and values["kind"] not in KINDS:
        raise ValueError("Unknown event type")
    for k in ("start","end"):
        if values[k]:
            values[k]=date.fromisoformat(values[k]).isoformat()
    if values["start"] and values["end"] and values["start"]>values["end"]:
        raise ValueError("Reversed range")
    page=int(one("page"))
    if not 0<=page<=1000000:
        raise ValueError("Invalid page")
    return values,page


def query(store,values,page):
    where=[]
    args=[]
    for k,clause in (("record","instr(lower(id), lower(?))>0"),("actor","actor=? COLLATE NOCASE"),
                     ("kind","kind=?"),("start","substr(at,1,10)>=?"),("end","substr(at,1,10)<=?")):
        if values.get(k):
            where.append(clause)
            args.append(values[k])
    source=" FROM ("+EVENTS+")"+(" WHERE "+" AND ".join(where) if where else "")
    with closing(store.connect()) as db:
        db.execute("BEGIN")
        count=db.execute("SELECT count(*)"+source,args).fetchone()[0]
        page=min(page,max(0,(count-1)//PAGE_SIZE))
        rows=db.execute("SELECT *"+source+" ORDER BY at DESC, kind DESC, seq DESC LIMIT ? OFFSET ?",
                        [*args,PAGE_SIZE,page*PAGE_SIZE]).fetchall()
    return count,page,rows


def changes(kind,old,new):
    before=json.loads(old) if old else {}
    after=json.loads(new)
    def project(data):
        if kind=="pricing":
            return {p["id"]+" / "+k:p.get(k) for p in data.get("plans",[])
                    for k in FIELDS[kind].split()}
        return {k:data[k] for k in FIELDS.get(kind,"").split() if k in data}
    a,b=project(before),project(after)
    def fmt(x):
        return escape(json.dumps(x,ensure_ascii=False) if x is not None else "—")
    return "".join(f"<li>{escape(field.replace('_',' '))}: {fmt(a.get(field))} → {fmt(b.get(field))}</li>"
                   for field in sorted(a.keys()|b.keys()) if a.get(field)!=b.get(field))


def panel(store,token,state=None):
    if state is None:
        return '''<form method="post" action="/#audit"><input type="hidden" name="action" value="history">
        <input type="hidden" name="token" value="'''+escape(token)+'''">
        <button name="audit_page" value="0">View audit timeline</button></form>'''
    values,page=state
    count,page,rows=query(store,values,page)
    parts=[f'''<section id="audit" style="overflow-wrap:anywhere"><h2>Audit timeline</h2>
    <p>Account and configuration changes · UTC · Newest first</p>
    <form method="post" action="/#audit">
    <input type="hidden" name="action" value="history">
    <input type="hidden" name="token" value="{escape(token)}">
    <div class="form-grid">''']
    for k,label in (("record","Account or record ID"),("actor","Changed by (exact)"),
                    ("start","From date"),("end","Through date")):
        typ="date" if k in ("start","end") else "text"
        parts.append(f'<label>{label}<input type="{typ}" name="audit_{k}" value="{escape(values.get(k,""))}" maxlength="160"></label>')
    parts.append('<label>Event type<select name="audit_kind"><option value="">All changes</option>')
    for k,label in KINDS.items():
        selected="selected" if values.get("kind")==k else ""
        parts.append(f'<option value="{k}" {selected}>{label}</option>')
    parts.append('</select></label></div><button name="audit_page" value="0">Filter history</button>')
    if page:
        parts.append(f' <button name="audit_page" value="{page-1}">Newer</button>')
    if (page+1)*PAGE_SIZE<count:
        parts.append(f' <button name="audit_page" value="{page+1}">Older</button>')
    noun="event" if count==1 else "events"
    parts.append(f'</form><p>{count} matching {noun} · Page {page+1}</p>')
    for at,kind,key,actor,version,_,old,new,op,role in rows:
        detail=escape(f"{role} · {op}") if kind=="identity" else "<ul>"+changes(kind,old,new)+"</ul>"
        parts.append(f'<details><summary>{escape(KINDS.get(kind,kind))} · {escape(key)} · v{version}</summary>'
                     f'<p>{escape(at[:19])} UTC · {escape(actor)}</p>{detail}</details>')
    return "".join(parts)+"</section>"

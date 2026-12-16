"""Versioned copy review for synthetic, unpublished campaigns only."""
import json
import re
from contextlib import closing
from datetime import datetime, timezone, date
from html import escape
from sponsorships import campaign, status


def validate(key, data):
    if (set(data) != {"partner","campaign","assignment","base","headline","description","state","note"}
            or not re.fullmatch(r"[a-z0-9_-]{3,40}",data["partner"])
            or not re.fullmatch(r"[a-z0-9-]{1,100}",data["campaign"])
            or key != f'{data["partner"]}:{data["campaign"]}:{data["assignment"]}'
            or data["state"] not in ("pending","approved","returned")
            or any(type(data[k]) is not int or data[k]<1 for k in ("assignment","base"))):
        raise ValueError("Invalid proposal")
    for field,size in (("headline",100),("description",250),("note",250)):
        value=data[field]
        if not isinstance(value,str) or len(value)>size or (field!="note" and not value.strip()):
            raise ValueError("Invalid copy")


def read(db,kind,key):
    row=db.execute("SELECT version,payload FROM records WHERE kind=? AND id=?",(kind,key)).fetchone()
    return (row[0],json.loads(row[1])) if row else (0,{})


def write(db,kind,key,payload,actor):
    row=db.execute("SELECT version,payload FROM records WHERE kind=? AND id=?",(kind,key)).fetchone()
    version=row[0]+1 if row else 1
    after=json.dumps(payload,sort_keys=True,ensure_ascii=False)
    db.execute("INSERT OR REPLACE INTO records VALUES (?,?,?,?)",(kind,key,version,after))
    db.execute("INSERT INTO audit(at,kind,id,version,before_json,after_json,actor) VALUES (?,?,?,?,?,?,?)",
               (datetime.now(timezone.utc).isoformat(),kind,key,version,row[1] if row else None,after,actor))


def apply(store,user,action,one):
    actor=user["username"]
    if (action,user["role"]) not in (("propose","partner"),("decide","owner")):
        raise PermissionError()
    with closing(store.connect()) as db:
        db.execute("BEGIN IMMEDIATE")
        key=one("request_id")
        version,request=read(db,"proposal",key)
        if version!=int(one("revision")):
            raise ValueError("Stale request")
        if action=="propose":
            assignment,member=read(db,"member",actor)
            cid=member.get("campaign")
            if not cid or not member["active"] or key!=f"{actor}:{cid}:{assignment}":
                raise PermissionError()
            base,current=read(db,"campaign",cid)
            if base!=int(one("base")) or current["state"]=="cancelled":
                raise ValueError("Campaign changed")
            request=dict(partner=actor,campaign=cid,assignment=assignment,base=base,
                         headline=one("headline").strip(),description=one("description").strip(),
                         state="pending",note="")
        else:
            if request.get("state")!="pending" or one("decision") not in ("approved","returned"):
                raise ValueError("Invalid decision")
            request.update(state=one("decision"),note=one("note").strip())
            if request["state"]=="approved":
                cid=request["campaign"]
                assignment,member=read(db,"member",request["partner"])
                base,current=read(db,"campaign",cid)
                if (assignment!=request["assignment"] or member.get("campaign")!=cid or not member["active"]
                        or base!=request["base"] or current["state"]=="cancelled"):
                    raise ValueError("Campaign or assignment changed")
                current.update(headline=request["headline"],description=request["description"])
                current.pop("duration_days",None)
                write(db,"campaign",cid,campaign(current,store.config),actor)
        validate(key,request)
        write(db,"proposal",key,request,actor)
        db.commit()


def hidden(token,key,revision):
    return f'''<input type="hidden" name="token" value="{escape(token)}">
        <input type="hidden" name="request_id" value="{escape(key)}">
        <input type="hidden" name="revision" value="{revision}">'''


def preview(record):
    return f'''<p>Sponsored · Local partner</p><h3>{escape(record["headline"])}</h3>
        <p>{escape(record["description"])}</p>'''


def partner_panel(store,name,token):
    with closing(store.connect()) as db:
        assignment,member=read(db,"member",name)
        cid=member.get("campaign")
        base,current=read(db,"campaign",cid)
        if not base:
            return "<p>No test campaign assigned.</p>"
        key=f"{name}:{cid}:{assignment}"
        revision,request=read(db,"proposal",key)
    html=f'''<h2>Your test campaign</h2><article>{preview(current)}
        <p>{escape(current["sponsor"])} · {escape(current["target"])} · {escape(status(current,date.today()))}</p>
        <p>{escape(current["start"])} – {escape(current["end"])}</p>
        <p style="overflow-wrap:anywhere">{escape(current["url"])}</p></article>'''
    if revision:
        html+=f'<p>Revision {revision} · {escape(request["state"])} · {escape(request["note"])}</p>'
        if request["state"]=="pending" and request["base"]!=base:
            html+="<p>The campaign changed. Review the latest copy and resubmit.</p>"
    if current["state"]=="cancelled":
        return html
    draft=request if request and request["state"]!="approved" else current
    return html+f'''<h2>Suggest changes</h2><form method="post">{hidden(token,key,revision)}
        <input type="hidden" name="base" value="{base}">
        <label>Headline<input name="headline" maxlength="100" required value="{escape(draft["headline"])}"></label>
        <label>Description<textarea name="description" maxlength="250" required style="min-height:100px">{escape(draft["description"])}</textarea></label>
        <button name="action" value="propose">Submit for owner review</button></form>'''


def owner_panel(store,token):
    cards=[]
    with closing(store.connect()) as db:
        for key,revision,payload in db.execute("SELECT id,version,payload FROM records WHERE kind='proposal' ORDER BY id"):
            req=json.loads(payload)
            if req["state"]!="pending":
                continue
            base,current=read(db,"campaign",req["campaign"])
            assignment,member=read(db,"member",req["partner"])
            stale=(base!=req["base"] or assignment!=req["assignment"] or not member.get("active")
                   or member.get("campaign")!=req["campaign"] or current.get("state")=="cancelled")
            approve='<p>Campaign or assignment changed. Return for review.</p>' if stale else '<button name="decision" value="approved">Apply test copy</button>'
            cards.append(f'''<article><h3>{escape(req["partner"])} · {escape(req["campaign"])}</h3>
                <details><summary>Current copy</summary>{preview(current) if current else ""}</details>
                {preview(req)}<form method="post">{hidden(token,key,revision)}
                <input type="hidden" name="action" value="decide">
                <label>Feedback<input name="note" maxlength="250"></label>{approve}
                <button name="decision" value="returned">Return to partner</button></form></article>''')
        events=db.execute("SELECT at,id,actor,after_json FROM audit WHERE kind='proposal' ORDER BY seq DESC LIMIT 100").fetchall()
    history=[]
    for at,key,actor,raw in events:
        event=json.loads(raw)
        history.append(f"<details><summary>{escape(at[:16])} · {escape(key)} · {escape(event['state'])}</summary>"
                       f"<p>By {escape(actor)}</p>{preview(event)}<p>{escape(event['note'])}</p></details>")
    return (f"<h2>Partner requests ({len(cards)})</h2>"+"".join(cards)
            +"<details><summary>Partner review history · latest 100</summary>"+"".join(history)+"</details>")

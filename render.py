"""Builds the public "What's Coming" page from the scraper's state.

One card per *project* (a case number), not per meeting, with plain-English
labels so anyone can follow it.
"""
import html
from municipal_directory import nearby_links, regional_groups, counties_with_results
import re
from datetime import date, timedelta
from urllib.parse import quote

# Per-town settings; scrape.py calls set_town() with the town's "display" block.
DEFAULT_TOWN = {
    "name": "Fuquay-Varina",
    "agenda_center": "https://www.fuquay-varina.org/AgendaCenter",
    "map_page": "https://www.fuquay-varina.org/304/Whats-Coming-to-Fuquay-Varina",
    "map_label": "What's Coming map",
    "contact": "the town Planning Department (919-552-1429)",
    "meeting_place": "John W. Byrne Municipal Building, 134 N. Main Street",
    "governing": "Town Board",
    "agenda_due": "friday_before",
    "canon": [["town board", "Town Board"], ["commissioner", "Town Board"],
              ["planning board", "Planning Board"], ["adjustment", "Board of Adjustment"]],
}
T = dict(DEFAULT_TOWN)


def set_town(name, display):
    T.clear()
    T.update(DEFAULT_TOWN)
    T.update(display or {})
    T["name"] = name
NEW_BADGE_DAYS = 7
RECENT_DAYS = 60

# prefix -> (label, filter group, plain-English meaning)
TYPES = {
    "REZ": ("Rezoning", "rezoning", "A request to change what can be built on this property."),
    "ANX": ("Annexation", "annexation", "A request to bring this property into town limits."),
    "SP": ("Site plan", "building", "A detailed plan for a new building or development."),
    "MSP": ("Master plan", "building", "A large-scale plan for a multi-part development."),
    "SD": ("Subdivision", "building", "A plan to split land into building lots."),
    "SUB": ("Subdivision", "building", "A plan to split land into building lots."),
    "PUD": ("Planned development", "building", "A large mixed-use or planned neighborhood."),
    "SUP": ("Special use permit", "permit", "Permission for a use that needs extra review."),
    "CUP": ("Conditional use", "permit", "Permission for a use that needs extra review."),
    "VAR": ("Variance", "permit", "An exception to a zoning rule."),
    "TCA": ("Rule change", "other", "A change to the town's development rules."),
}
GROUPS = [
    ("all", "All"),
    ("rezoning", "Rezonings"),
    ("annexation", "Annexations"),
    ("building", "New development"),
    ("permit", "Permits & exceptions"),
]
ADDR_START = re.compile(r"^\d")


def esc(s):
    return html.escape(str(s), quote=True)


def fmt(d):
    return d.strftime("%b %-d, %Y")


def board_label(name):
    return canon_board(name) or (name or "Meeting")


def canon_board(text):
    """Map a calendar title or agenda board name to one of the town's boards."""
    t = (text or "").lower()
    for keyword, label in T["canon"]:
        if keyword in t:
            return label
    return None


def fmt_time(hhmm):
    if not hhmm:
        return ""
    h, m = int(hhmm[:2]), int(hhmm[3:5])
    return f"{(h % 12) or 12}:{m:02d} {'AM' if h < 12 else 'PM'}"


def agenda_due(d):
    """Friday before the meeting (the town posts agendas by 5 pm that day)."""
    return d - timedelta(days=((d.weekday() - 4) % 7) or 7)


def parse_context(ctx):
    """Pull a short 'what' and applicant from lines like
    'Zoning Map Amendment - Jane Doe, Acme Surveying - 210 S West Street - PIN ... -'."""
    parts = [p.strip() for p in re.split(r"\s+-\s+", ctx or "")]
    what = applicant = None
    if parts and len(parts[0]) <= 70 and not re.search(r"\d", parts[0]):
        what = parts[0]
        if len(parts) > 1:
            p = parts[1]
            if (len(p) <= 90 and not ADDR_START.match(p) and not p.upper().startswith("PIN")
                    and not re.search(r"\d{5,}", p)):
                applicant = p
    return what, applicant


def build_projects(state, today):
    projects = {}
    for a in sorted(state["agendas"].values(), key=lambda a: a["meeting_date"]):
        md = date.fromisoformat(a["meeting_date"])
        fresh = (not a.get("baseline")) and (
            today - date.fromisoformat(a["first_seen"]) <= timedelta(days=NEW_BADGE_DAYS)
        )
        for it in a["items"]:
            p = projects.setdefault(
                it["case"],
                {"case": it["case"], "address": None, "acres": None, "pins": [],
                 "context": "", "appearances": [], "new": False},
            )
            if it.get("title"):
                p["title"] = it["title"]
            if p["address"] is None and it["address"]:
                p["address"], p["context"] = it["address"], it["context"]
            elif not p["context"]:
                p["context"] = it["context"]
            p["acres"] = p["acres"] or it["acres"]
            for pin in it.get("pins", []):
                if pin not in p["pins"]:
                    p["pins"].append(pin)
            p["appearances"].append({"date": md, "board": board_label(a["board"]), "url": a["url"]})
            p["new"] = p["new"] or fresh
    for p in projects.values():
        p["last"] = max(x["date"] for x in p["appearances"])
    return sorted(projects.values(), key=lambda p: (p["last"], p["case"]), reverse=True)


def type_of(case):
    if re.fullmatch(r"Z\d{7}[A-Z]?",case):
        return TYPES["REZ"]
    if re.fullmatch(r"B\d{7}",case):
        return ("Adjustment","permit","Board of Adjustment request")
    if re.fullmatch(r"COA\d{7}",case):
        return ("Historic review","permit","Historic preservation request")
    prefix = case.split(" ")[0]
    return TYPES.get(prefix, ("Other", "other", "A development item on a town agenda."))


def project_card(p):
    label, group, meaning = type_of(p["case"])
    if p.get("title") and p["case"].startswith("PR "):
        label, group, meaning = TYPES["ANX" if "annexation" in p["context"].lower() else "REZ"]
    what, applicant = parse_context(p["context"])
    new = '<span class="new">New</span>' if p["new"] else ""
    if p["address"]:
        q = quote(f"{p['address']}, {T['name']}, NC")
        title = esc(p["address"])
        maplink = (f'<a class="map" href="https://www.google.com/maps/search/?api=1&amp;query={q}" '
                   f'target="_blank" rel="noopener">View on map &#8599;</a>')
    else:
        title, maplink = esc(p.get("title") or "Address not listed"), ""
    facts = []
    if what:
        facts.append(esc(what))
    else:
        facts.append(esc(meaning))
    if applicant:
        facts.append(f"Requested by {esc(applicant)}")
    if p["acres"]:
        facts.append(f"{esc(p['acres'])} acres")
    steps = "".join(
        f'<li><span class="dot"></span><span class="when">{fmt(x["date"])}</span>'
        f'<span class="what">{esc(x["board"])}</span>'
        f'<a href="{esc(x["url"])}" target="_blank" rel="noopener">Agenda &#8599;</a></li>'
        for x in sorted(p["appearances"], key=lambda x: x["date"], reverse=True)
    )
    pins = ""
    if p["pins"]:
        pins = f'<p class="pins">Parcel ID{"s" if len(p["pins"]) > 1 else ""}: {esc(", ".join(p["pins"]))}</p>'
    search = esc(f'{p["address"] or p.get("title") or ""} {p["case"]} {applicant or ""}'.lower())
    return (
        f'<article class="card" data-group="{group}" data-search="{search}">'
        f'<div class="row"><span class="chip t-{group}">{esc(label)}</span>{new}'
        f'<span class="case">{esc(p["case"])}</span></div>'
        f'<h3>{title}</h3>{maplink}'
        f'<p class="facts">{" &middot; ".join(facts)}</p>'
        f'<ol class="steps">{steps}</ol>{pins}</article>'
    )


def upcoming_html(state, today):
    items = {}
    for m in state.get("meetings", []):
        if m["date"] >= today.isoformat():
            items[(m["date"], m["board"])] = {
                "date": m["date"], "board": m["board"], "time": m.get("time"),
                "url": m.get("url"), "agenda": None, "canceled": m.get("canceled", False)}
    for a in state["agendas"].values():
        if a["meeting_date"] >= today.isoformat():
            board = canon_board(a["board"]) or board_label(a["board"])
            it = items.setdefault((a["meeting_date"], board), {
                "date": a["meeting_date"], "board": board, "time": None, "url": None, "agenda": None,
                "canceled": False})
            it["agenda"] = a
    horizon = (today + timedelta(days=45)).isoformat()
    items = {k: v for k, v in items.items() if v["date"] <= horizon or v["agenda"]}
    if not items:
        return ('<p class="empty">No upcoming meetings found right now. This page checks the town '
                'calendar every morning.</p>')
    cards = []
    for it in sorted(items.values(), key=lambda i: (i["date"], i["board"]))[:8]:
        d = date.fromisoformat(it["date"])
        a = it["agenda"]
        if it.get("canceled") and not a:
            status = '<span class="mstatus wait">Canceled</span>'
            href = it["url"] or T["agenda_center"]
        elif a:
            n = len(a["items"])
            status = (f'<span class="mstatus ok">Agenda posted &middot; {n} development '
                      f'item{"s" if n != 1 else ""}</span>')
            if a.get("metadata_only"):
                status = '<span class="mstatus wait">Agenda link · Cases not indexed</span>'
            href = a["url"]
        elif T.get("agenda_note"):
            status = f'<span class="mstatus wait">{esc(T["agenda_note"])}</span>'
            href = T["agenda_center"]
        elif T.get("agenda_due") != "friday_before":
            status = '<span class="mstatus wait">Agenda not posted yet</span>'
            href = it["url"] or T["agenda_center"]
        else:
            due = agenda_due(d)
            status = ('<span class="mstatus wait">Agenda not posted yet</span>' if today > due else
                      f'<span class="mstatus wait">Agenda due by {due.strftime("%a %b %-d")}</span>')
            href = it["url"] or T["agenda_center"]
        when = fmt_time(it["time"])
        cards.append(
            f'<a class="meeting" href="{esc(href)}" target="_blank" rel="noopener">'
            f'<span class="day">{d.strftime("%a")}</span><span class="num">{d.strftime("%-d")}</span>'
            f'<span class="mon">{d.strftime("%b")}</span>'
            f'<span class="mname">{esc(it["board"])}</span>'
            f'{f"<span class=mtime>{when}</span>" if when else ""}{status}</a>'
        )
    return f'<div class="meetings">{"".join(cards)}</div>'



PLACEHOLDER_DATE = "2025-06-10"  # the town's map reuses this when a date was never recorded
BUSINESS_TYPES = {"Non-Residential", "Business & Expansion"}
STAGES = [("In review", "proposed"), ("Approved", "approved"),
          ("Building", "construction_start"), ("Done", "completed")]
STATUS_STAGE = {"proposed": 0, "approved": 1, "under construction": 2, "completed": 3}
STATUS_LABEL = {"proposed": "Proposed", "under review": "Under review", "approved": "Approved",
                "under construction": "Building now", "completed": "Completed"}
KIND_LABEL = {"Non-Residential": "New commercial", "Business & Expansion": "Expansion",
              "Residential": "Homes"}


CHIP = {"business": "rezoning", "homes": "building", "other": "annexation"}


def project_group(p):
    return p.get("group") or ("business" if p.get("type") in BUSINESS_TYPES else "homes")


def real_date(s):
    return s if s and s != PLACEHOLDER_DATE else None


def last_activity(p):
    ds = [real_date(v) for v in p["dates"].values()]
    return max([d for d in ds if d] or ["0000-00-00"])


def fmt_area(v):
    m = re.search(r"\d[\d,]*(?:\.\d+)?", str(v or ""))
    if not m:
        return None
    return f"{float(m.group(0).replace(',', '')):,.0f} sq ft"


def effective_status(p):
    """The town's status, bumped forward if it recorded a later real date
    (e.g. a completion date on a project still labeled Approved)."""
    st = (p["status"] or "").lower()
    if st == "propsoed":
        st = "proposed"
    stage = STATUS_STAGE.get(st)
    if stage is None:
        return st
    for i, (_, key) in enumerate(STAGES):
        if i > stage and real_date(p["dates"].get(key)):
            stage = i
    return {v: k for k, v in STATUS_STAGE.items()}[stage]


def dev_card(p, today):
    from business_names import mentions, title_mentions
    names = title_mentions(p)
    references = [n for n in mentions(p) if n not in names]
    st = effective_status(p)
    from source_records import public_url, reversed_dates, conflict_pairs, date_evidence, action_context
    conflict = reversed_dates(p, PLACEHOLDER_DATE)
    stage = STATUS_STAGE.get(st, -1)
    label = STATUS_LABEL.get(st, p["status"] or "Status unknown")
    kind = p.get("kind") or KIND_LABEL.get(p["type"], p["type"] or "Project")
    grp = project_group(p)
    badges = ""
    hd = p.get("hearing_date")
    if hd and hd >= today.isoformat():
        badges += f'<span class="new">Public hearing {fmt(date.fromisoformat(hd))}</span>'
    if p.get("status_changed"):
        d = date.fromisoformat(p["status_changed"])
        if (today - d).days <= 30:
            badges += f'<span class="new">Moved to {esc(label)} &middot; {fmt(d)}</span>'
    elif not p.get("baseline") and p.get("first_seen") and \
            (today - date.fromisoformat(p["first_seen"])).days <= 14:
        badges += '<span class="new">New</span>'
    steps = []
    for i, (lab, key) in enumerate(STAGES):
        if stage < 0 or conflict:
            break
        if i == 0 and st == "proposed":
            lab = "Proposed"
        cls = "done" if (i < stage or stage == 3) else "current" if i == stage else "todo"
        d = real_date(p["dates"].get(key))
        when = f'<span class="sd">{fmt(date.fromisoformat(d))}</span>' if d else ""
        steps.append(f'<li class="{cls}"><span class="mk"></span><span class="sl">{lab}</span>{when}</li>')
    from business_evidence import opening_label
    from verified_tenants import tenants
    businesses = tenants(T.get('name'),p,today)
    tenant_html = ''
    if businesses:
        tenant_html = '<div class="tenant-status"><p><strong>Individual business statuses</strong></p>' + ''.join(f'<p><strong>{esc(b["name"])}</strong> — {esc(b["label"])}<br>{esc(b["location"])} · Verified {esc(b["verified"])} · <a href="{esc(b["source"])}" rel="noopener" target="_blank">Official source</a></p>' for b in businesses) + '<p>The stage above applies to the municipal application, not each business.</p></div>'
    facts = []
    if conflict:
        facts.append("The source dates are out of sequence. Check the municipal record for the timeline.")
        labels = dict((key, label) for label, key in STAGES)
        for pair in conflict_pairs(p, PLACEHOLDER_DATE):
            facts.append(esc(f"{labels[pair['earlier_field']]} {pair['earlier_date']} follows "
                             f"{labels[pair['later_field']]} {pair['later_date']}"))
    if action := action_context(T.get("name"), p):
        facts.append(f'{esc(action[0])} <a href="{esc(action[1])}">Review source</a>')
    if evidence := date_evidence(T.get("name"), p):
        facts.append(f'<a href="{esc(evidence)}">Town submission report</a>')
    if grp == 'business' and not businesses:
        facts.append(esc(opening_label(p)))
    if names:
        facts.append("Business named in project title: " + esc(", ".join(names)))
    if references:
        facts.append("Business mentioned in the record (connection not confirmed): " + esc(", ".join(references)))
    if p.get("lots"):
        facts.append(f"Lots: {esc(p['lots'])}")
    if p.get("mf_units"):
        facts.append(f"Apartments/condos: {esc(p['mf_units'])}")
    if p.get("non_res_sq_ft"):
        area = fmt_area(p["non_res_sq_ft"])
        if area:
            facts.append(f"Commercial space: {area}")
    links = []
    if p.get("lat") and p.get("lon"):
        links.append(f'<a href="https://www.google.com/maps/search/?api=1&amp;query={p["lat"]},{p["lon"]}" '
                     f'target="_blank" rel="noopener">View on map &#8599;</a>')
    if (p.get("coordinate_source") or "").startswith("https://"):
        links.append(f'<a href="{esc(p["coordinate_source"])}" target="_blank" rel="noopener">AddressNC location</a>')
    if (p.get("address_source") or "").startswith("https://"):
        links.append(f'<a href="{esc(p["address_source"])}" target="_blank" rel="noopener">Source for this address</a>')
    official = public_url(T.get("name"), p)
    if official:
        caption = (p.get("link_label") or "Town project page") if official == p.get("link") else "Official data record"
        links.append(f'<a href="{esc(official)}" target="_blank" rel="noopener">{esc(caption)} &#8599;</a>')
    if (p.get("additional_source") or "").startswith("https://"):
        links.append(f'<a href="{esc(p["additional_source"])}" target="_blank" rel="noopener">Supporting source &#8599;</a>')
    timeline = '<ol class="stages">' + "".join(steps) + '</ol>' if steps else ""
    desc = esc(p["description"]) if p.get("description") else "No description posted by the town."
    group = esc(st.replace(" ", "-") or "unknown")
    number = f'<span class="case">{esc(p["number"])}</span>' if p.get("number") else ""
    search = esc(f'{p["name"]} {p.get("description") or ""}'.lower())
    return (
        f'<article class="card nn-municipal-development" data-group="{group}" data-search="{search}">'
        f'<div class="row"><span class="chip t-{CHIP[grp]}">{esc(kind)}</span>'
        f'<span class="status s-{group}">{esc(label)}</span>{badges}{number}</div>'
        f'<h3>{esc(p["name"])}</h3>'
        f'{timeline}{tenant_html}'
        f'<p class="desc">{desc}</p><button type="button" class="more">Read more</button>'
        f'{("<p class=facts>" + " &middot; ".join(facts) + "</p>") if facts else ""}'
        f'<p class="links">{" &nbsp;&middot;&nbsp; ".join(links)}</p></article>'
    )


def dev_section(sec_id, title, sub, projects, today, status_filters=True):
    # Coming-soon first: in review, then approved, then building, then finished; newest first within
    # each stage, then A-Z (projects with no dates keep a stable alphabetical order).
    order = {"proposed": 0, "approved": 1, "under construction": 2, "completed": 3}
    projects = sorted(projects, key=lambda p: p["name"].lower())
    projects.sort(key=last_activity, reverse=True)
    projects.sort(key=lambda p: order.get(effective_status(p), 4))
    counts = {}
    for p in projects:
        counts[effective_status(p)] = counts.get(effective_status(p), 0) + 1
    btns = [("all", f"All ({len(projects)})")]
    for key in sorted(counts, key=lambda x:(order.get(x,4),x)):
        lab = STATUS_LABEL.get(key, key.capitalize() or "Status unknown")
        btns.append((esc(key.replace(" ", "-") or "unknown"), f"{lab} ({counts[key]})"))
    buttons = "".join(
        f'<button type="button" data-group="{g}" aria-pressed="{"true" if g == "all" else "false"}">{esc(l)}</button>'
        for g, l in btns)
    cards = "".join(dev_card(p, today) for p in projects)
    return (
        f'<section class="fsec" id="{sec_id}"><h2>{esc(title)}</h2><p class="sub">{sub}</p>'
        f'<div class="tools"><div class="filters">{buttons}</div>'
        f'<input class="search" type="search" placeholder="Search by name or street" aria-label="Search {esc(title)}"></div>'
        f'<div class="grid">{cards}</div>'
        f'<p class="none">Nothing matches. Try a different filter or search.</p></section>'
    )


def recent_changes(projects, today):
    rows = []
    for p in projects:
        if p.get("status_changed") and (today - date.fromisoformat(p["status_changed"])).days <= 30:
            rows.append((p["status_changed"], f'<b>{esc(p["name"])}</b> moved from '
                         f'{esc(p.get("previous_status") or "?")} to {esc(p["status"])}'))
        elif not p.get("baseline") and p.get("first_seen") and \
                (today - date.fromisoformat(p["first_seen"])).days <= 30:
            rows.append((p["first_seen"], f'<b>{esc(p["name"])}</b> was added ({esc(p["status"] or "status unknown")})'))
    if not rows:
        return ""
    rows.sort(reverse=True)
    items = "".join(f"<li><span class='when'>{fmt(date.fromisoformat(d))}</span> {t}</li>" for d, t in rows[:10])
    return f'<div class="changes"><h3>Changed in the last 30 days</h3><ul>{items}</ul></div>'


CSS = """
:root{--bg:#f6f4ee;--surface:#fff;--ink:#1c2a26;--mute:#5a6762;--line:#e3dfd2;--brand:#1f6b4f;--brand-soft:#e3f1ea;
--new:#c2410c;--shadow:0 1px 2px rgba(28,42,38,.06),0 4px 14px rgba(28,42,38,.05);
--rezoning:#1d4f9c;--rezoning-bg:#e5edfa;--annexation:#74379a;--annexation-bg:#f0e6f7;
--building:#9a5200;--building-bg:#fcefd9;--permit:#0b6f69;--permit-bg:#dcf2f0;--other:#4f5a56;--other-bg:#ecece6}
@media (prefers-color-scheme:dark){:root{--bg:#121816;--surface:#1b2420;--ink:#e9efec;--mute:#9db0a8;--line:#2d3a35;
--brand:#5fc79a;--brand-soft:#1d3329;--new:#fb923c;--shadow:none;
--rezoning:#8db4f2;--rezoning-bg:#1c2b44;--annexation:#cfa2ea;--annexation-bg:#2e2040;
--building:#f2bd73;--building-bg:#3b2b12;--permit:#6fd6cf;--permit-bg:#113634;--other:#b5c0bb;--other-bg:#26302c}}
*{box-sizing:border-box}
body{margin:0;background:var(--bg);color:var(--ink);font:17px/1.55 Inter,system-ui,-apple-system,Segoe UI,sans-serif}
a{color:var(--brand)}
.wrap{max-width:920px;margin:0 auto;padding:0 16px 56px}
header{padding:40px 0 20px}
.kicker{font-size:.8rem;letter-spacing:.12em;text-transform:uppercase;color:var(--brand);font-weight:700;margin:0 0 8px}
h1{font:700 clamp(2rem,6vw,3.2rem)/1.08 Fraunces,Georgia,serif;margin:0 0 12px;letter-spacing:-.01em}
.lede{font-size:1.12rem;color:var(--mute);max-width:640px;margin:0}
.stats{display:grid;grid-template-columns:repeat(2,minmax(0,1fr));gap:12px;margin:22px 0 6px;max-width:440px}
.stat{background:var(--surface);border:1px solid var(--line);border-radius:14px;padding:12px 18px;box-shadow:var(--shadow)}
.stat b{display:block;font:700 1.7rem/1.1 Fraunces,Georgia,serif;color:var(--brand)}
.stat span{font-size:.85rem;color:var(--mute)}
.checked{font-size:.85rem;color:var(--mute);margin:8px 0 0}
h2{font:700 1.5rem/1.2 Fraunces,Georgia,serif;margin:40px 0 4px}
.sub{color:var(--mute);margin:0 0 16px;font-size:.95rem}
details.how{background:var(--brand-soft);border-radius:14px;padding:14px 18px;margin-top:20px}
details.how summary{cursor:pointer;font-weight:600}
details.how ol{margin:12px 0 4px;padding-left:20px} details.how li{margin:6px 0}
.meetings{display:grid;grid-template-columns:repeat(auto-fill,minmax(150px,1fr));gap:12px}
.meeting{display:grid;justify-items:center;text-align:center;background:var(--surface);border:1px solid var(--line);
border-radius:14px;padding:14px 10px;text-decoration:none;color:var(--ink);box-shadow:var(--shadow)}
.meeting:hover{border-color:var(--brand)}
.day{font-size:.75rem;text-transform:uppercase;letter-spacing:.1em;color:var(--mute)}
.num{font:700 2rem/1 Fraunces,Georgia,serif;color:var(--brand)} .mon{font-size:.85rem;color:var(--mute)}
.mname{font-weight:600;margin-top:6px} .mtime{font-size:.85rem;color:var(--mute)}
.mstatus{font-size:.78rem;margin-top:8px;border-radius:999px;padding:2px 10px}
.mstatus.ok{background:var(--brand-soft);color:var(--brand);font-weight:600} .mstatus.wait{background:var(--other-bg);color:var(--other)}
.empty{background:var(--surface);border:1px dashed var(--line);border-radius:14px;padding:16px 18px;color:var(--mute);margin:0}
.tools{display:flex;flex-wrap:wrap;gap:10px;align-items:center;margin:8px 0 18px;position:sticky;top:0;background:var(--bg);padding:10px 0;z-index:2}
.filters{display:flex;flex-wrap:wrap;gap:8px}
.filters button{font:inherit;font-size:.92rem;border:1px solid var(--line);background:var(--surface);color:var(--ink);
border-radius:999px;padding:7px 14px;cursor:pointer}
.filters button[aria-pressed=true]{background:var(--brand);border-color:var(--brand);color:#fff}
.search{flex:1;min-width:200px;font:inherit;border:1px solid var(--line);background:var(--surface);color:var(--ink);
border-radius:999px;padding:8px 16px}
.grid{display:grid;grid-template-columns:repeat(auto-fill,minmax(min(100%,400px),1fr));gap:16px}
.card{background:var(--surface);border:1px solid var(--line);border-radius:16px;padding:18px 20px;box-shadow:var(--shadow)}
.card[hidden]{display:none}
.row{display:flex;align-items:center;gap:8px;flex-wrap:wrap;margin-bottom:10px}
.chip{font-size:.78rem;font-weight:700;border-radius:999px;padding:3px 11px}
.t-rezoning{background:var(--rezoning-bg);color:var(--rezoning)} .t-annexation{background:var(--annexation-bg);color:var(--annexation)}
.t-building{background:var(--building-bg);color:var(--building)} .t-permit{background:var(--permit-bg);color:var(--permit)}
.t-other{background:var(--other-bg);color:var(--other)}
.new{background:var(--new);color:#fff;font-size:.72rem;font-weight:700;border-radius:6px;padding:2px 8px;text-transform:uppercase;letter-spacing:.05em}
.case{margin-left:auto;font:.8rem ui-monospace,Menlo,monospace;color:var(--mute)}
.card h3{font:700 1.3rem/1.25 Fraunces,Georgia,serif;margin:0 0 2px}
.map{font-size:.88rem}
.facts{margin:10px 0 12px;color:var(--ink)}
.steps{list-style:none;margin:0;padding:12px 0 0;border-top:1px solid var(--line);display:grid;gap:8px}
.steps li{display:flex;gap:10px;align-items:baseline;flex-wrap:wrap;font-size:.92rem}
.dot{width:9px;height:9px;border-radius:50%;background:var(--brand);flex:none;align-self:center}
.when{color:var(--mute);min-width:86px} .what{font-weight:600}
.steps a{margin-left:auto;font-size:.85rem}
.pins{margin:12px 0 0;font-size:.78rem;color:var(--mute);word-break:break-word}
.none{display:none;text-align:center;color:var(--mute);padding:28px 0}
footer{margin-top:48px;padding-top:18px;border-top:1px solid var(--line);color:var(--mute);font-size:.88rem}
@media (max-width:520px){body{font-size:16px}header{padding-top:28px}.steps a{margin-left:0}}
.nav{display:flex;flex-wrap:wrap;gap:8px;margin:18px 0 0}
.nav a{border:1px solid var(--line);background:var(--surface);color:var(--ink);text-decoration:none;border-radius:999px;padding:6px 14px;font-size:.92rem}
.nav a:hover{border-color:var(--brand)}
.status{font-size:.78rem;font-weight:700;border-radius:999px;padding:3px 11px;background:var(--other-bg);color:var(--other)}
.s-proposed{background:var(--building-bg);color:var(--building)} .s-approved{background:var(--rezoning-bg);color:var(--rezoning)}
.s-under-construction{background:var(--brand-soft);color:var(--brand)} .s-completed{background:var(--permit-bg);color:var(--permit)}
.stages{list-style:none;display:grid;grid-template-columns:repeat(4,1fr);margin:6px 0 12px;padding:0;gap:4px}
.stages li{display:grid;justify-items:center;text-align:center;position:relative;font-size:.78rem;color:var(--mute);padding-top:2px}
.stages li:not(:last-child)::after{content:"";position:absolute;top:9px;left:calc(50% + 10px);right:calc(-50% + 10px);height:2px;background:var(--line)}
.stages li.done:not(:last-child)::after{background:var(--brand)}
.mk{width:16px;height:16px;border-radius:50%;border:2px solid var(--line);background:var(--surface);position:relative;z-index:1}
.stages li.done .mk{background:var(--brand);border-color:var(--brand)}
.stages li.current .mk{border-color:var(--brand);box-shadow:0 0 0 4px var(--brand-soft);background:var(--surface)}
.stages li.current .sl{color:var(--ink);font-weight:700} .stages li.done .sl{color:var(--ink)}
.sl{margin-top:4px;line-height:1.2} .sd{font-size:.7rem;color:var(--mute);margin-top:2px}
.desc{margin:6px 0 4px;display:-webkit-box;-webkit-line-clamp:3;-webkit-box-orient:vertical;overflow:hidden}
.desc.open{display:block}
.more{font:inherit;font-size:.85rem;background:none;border:0;color:var(--brand);padding:0;cursor:pointer;text-decoration:underline}
.links{margin:12px 0 0;font-size:.88rem}
.changes{background:var(--brand-soft);border-radius:14px;padding:12px 18px;margin:20px 0 0}
.changes h3{margin:0 0 6px;font-size:1rem} .changes ul{margin:0;padding-left:18px} .changes .when{color:var(--mute);font-size:.85rem}
"""

JS = """
(function(){
  [].slice.call(document.querySelectorAll('.fsec')).forEach(function(sec){
    var cards=[].slice.call(sec.querySelectorAll('.card')),btns=[].slice.call(sec.querySelectorAll('.filters button')),
        q=sec.querySelector('.search'),none=sec.querySelector('.none'),group='all';
    function apply(){
      var t=(q.value||'').toLowerCase().trim(),shown=0;
      cards.forEach(function(c){
        var ok=(group==='all'||c.dataset.group===group)&&(!t||c.dataset.search.indexOf(t)>-1);
        c.hidden=!ok; if(ok)shown++;
      });
      none.style.display=shown?'none':'block';
    }
    btns.forEach(function(b){b.addEventListener('click',function(){
      group=b.dataset.group; btns.forEach(function(x){x.setAttribute('aria-pressed',x===b)}); apply();});});
    q.addEventListener('input',apply);
  });
  [].slice.call(document.querySelectorAll('.more')).forEach(function(b){
    b.addEventListener('click',function(){
      var d=b.previousElementSibling,open=d.classList.toggle('open');b.textContent=open?'Show less':'Read more';});
  });
})();
"""


# Recent commercial agenda leads are not confirmed openings or construction.
COMMERCIAL_LEAD = re.compile(r"\b(?:restaurant|drive.through|drive.thru|coffee shop|grocery store|retail store|shopping cent(?:er|re)|hotel|car wash|gas station|convenience store|commercial development|commercial site plan|industrial park|warehouse|medical office|daycare|child care center)\b", re.I)
LEAD_EXCLUDE = re.compile(r"\b(?:denied|withdrawn|closed permanently|existing only|text amendment|ordinance amendment|from commercial to residential)\b", re.I)

def commercial_agenda_leads(state, today):
    leads = []
    existing = list((state.get("projects") or {}).values())
    for p in build_projects(state, today):
        if not (today - timedelta(days=365) <= p["last"] <= today + timedelta(days=90)):
            continue
        context = p["context"] or ""
        if not COMMERCIAL_LEAD.search(context) or LEAD_EXCLUDE.search(context):
            continue
        if p["address"] and any(p["address"].lower() in (x.get("description") or "").lower() or p["address"].lower() in (x.get("name") or "").lower() for x in existing):
            continue
        leads.append(p)
    return leads


def research_links_html():
    links = T.get("research_links", [])
    if not links: return ""
    return '<section><h2>Additional research sources</h2><p class="sub">Public reference pages for manual review; not automated feeds.</p><ul>'+ "".join(f'<li><a href="{esc(url)}">{esc(label)}</a></li>' for label,url in links if url.startswith("https://")) + "</ul></section>"


from publish_business_registry import business_preview

def harnett_directory():
    towns = ("Angier", "Coats", "Dunn", "Erwin", "Lillington")
    if T["name"] in towns:
        return '<p><a href="../harnett-county/">All Harnett County projects and townships</a></p>'
    if T["name"] != "Harnett County":
        return ""
    areas = ("Anderson Creek","Averasboro","Barbecue","Black River","Buckhorn","Duke",
             "Grove","Hectors Creek","Johnsonville","Lillington","Neills Creek",
             "Stewarts Creek","Upper Little River")
    municipal = "".join(f'<a href="../{name.lower()}/">{name} &rsaquo;</a>' for name in towns)
    locations = "".join(f'<a href="../search/?q={quote(area+" Township")}">{area}</a>' for area in areas)
    return f"""<section class="county-guide">
<style>
.county-guide .local-links{{display:grid;grid-template-columns:repeat(auto-fit,minmax(min(100%,142px),1fr));gap:8px;margin:12px 0 18px}}
.county-guide .local-links a{{display:flex;align-items:center;min-height:46px;border:1px solid var(--line);border-radius:12px;padding:10px 12px;line-height:1.3;overflow-wrap:anywhere;background:var(--surface);color:var(--brand);font-weight:650;text-decoration:none}}
.county-guide .local-links a:hover{{border-color:currentColor}}
</style><h2>Explore Harnett County</h2>
<p>Choose a municipality or browse county records below. <a href="../search/?q=Harnett">Search across the county</a></p>
<div class="local-links">{municipal}</div>
<p class="sub">Also crossing the county line · <a href="../benson/">Benson</a> · <a href="../broadway/">Broadway</a> · <a href="../fuquay-varina/">Fuquay-Varina</a></p>
<details class="how" id="townships"><summary>Browse all 13 townships</summary>
<p>Find records with a verified township across county and municipal pages. Township boundaries differ from town limits.</p>
<div class="local-links">{locations}</div>
<a href="https://gis.harnett.org/mapgallery/PDF/Harnett_TownshipsTrue_36x48.pdf">Official township map</a></details>
<p>County sources · <a href="../county-leads/harnett/">Commercial permits</a> · <a href="../county-leads/harnett-projects/">Planning leads</a> · <a href="../map/?town=Harnett%20County">Map</a></p></section>"""


def render_page(state, today):
    projects = build_projects(state, today)
    cutoff = today - timedelta(days=RECENT_DAYS)
    recent = [p for p in projects if p["last"] >= cutoff]
    earlier = [p for p in projects if p["last"] < cutoff]
    n_up = upcoming_html(state, today).count('class="meeting"')
    dev = list((state.get("projects") or {}).values())
    biz = [p for p in dev if project_group(p) == "business"]
    homes = [p for p in dev if project_group(p) == "homes"]
    other = [p for p in dev if project_group(p) == "other"]
    n_building = sum(1 for p in biz if effective_status(p) == "under construction")
    n_review = sum(1 for p in biz if (p["status"] or "").lower() in ("proposed", "approved"))

    def grid(ps):
        return f'<div class="grid">{"".join(project_card(p) for p in ps)}</div>' if ps else ""

    buttons = "".join(
        f'<button type="button" data-group="{g}" aria-pressed="{"true" if g == "all" else "false"}">{esc(l)}</button>'
        for g, l in GROUPS
    )
    leads = commercial_agenda_leads(state, today)
    lead_cases = {p["case"] for p in leads}
    recent = [p for p in recent if p["case"] not in lead_cases]
    earlier = [p for p in earlier if p["case"] not in lead_cases]
    coverage = state.get("project_coverage", "unknown")
    lead_html = (
        '<section id="commercial-leads"><h2>Potential upcoming businesses</h2>'
        '<p class="sub">Commercial proposals found in recent public agendas. These are leads, not confirmed openings or approvals.</p>'
        + grid(leads) + '</section>'
    ) if leads else ""
    coverage_html = (
        '<p class="sub">Development source unavailable or not connected. Agenda coverage may be incomplete; zero records does not mean no upcoming businesses.</p>'
    ) if coverage != "available" else ""
    if (T.get("cumberland") or T.get("moore") or T.get("curated")) and coverage != "available":
        coverage_html = '<p class="sub">Selected records from local sources. A full development feed is not connected. Check the linked sources for other applications and meeting dates.</p>'
    if T["name"] in ("Angier","Coats","Dunn","Erwin","Lillington","Harnett County"):
        coverage_html = '<p class="sub">Selected planning records and verified research. See <a href="../source-health/">source coverage</a> for gaps and refresh results.</p>'
    from county_permit_summary import TOWNS as permit_towns
    if T.get("cumberland") and T["name"] in permit_towns:
        coverage_html += '<p><a href="../county-leads/cumberland/">County permit applications by town</a></p>'
    from business_evidence import evidence_groups
    evidence = [g for g in evidence_groups(biz) if len(g) > 1]
    evidence_html = (
        '<section id="related-evidence"><h2>Related project evidence</h2><p class="sub">Matching records are grouped for review; original project records are retained.</p>'
        + ''.join('<article class="card"><h3>' + esc(g[0]["name"]) + '</h3><ul>' + ''.join(
            '<li><a href="' + esc(p["link"]) + '">' + esc(p["name"]) + '</a> · ' + esc(p.get("status")) + '</li>' for p in g
        ) + '</ul></article>' for g in evidence) + '</section>'
    ) if evidence else ""
    biz_html = dev_section(
        "businesses", "Businesses & commercial projects",
        "New stores, offices, and business expansions, with where each one stands. "
        "Status and evidence come from public records and linked research sources.", biz, today) if biz else ""
    homes_html = dev_section(
        "homes", "Homes & neighborhoods",
        "New subdivisions and housing developments, with the same progress tracker.", homes, today) if homes else ""
    other_html = dev_section(
        "other", "Annexations & other requests",
        "Requests to join the town, rezoning hearings, and other projects that don&rsquo;t fit above.",
        other, today) if other else ""
    stats = (f'<div class="stat"><b>{len(biz)}</b><span>business projects tracked</span></div>'
             f'<div class="stat"><b>{n_building}</b><span>recorded under construction</span></div>') if biz else (
             f'<div class="stat"><b>{len(recent)}</b><span>projects on recent agendas</span></div>'
             f'<div class="stat"><b>{n_up}</b><span>upcoming meetings</span></div>')
    if dev and not biz:
        stats = (f'<div class="stat"><b>{len(dev)}</b><span>development records</span></div>'
                 f'<div class="stat"><b>{len(homes)}</b><span>housing records</span></div>')
    nav = ('<nav class="nav" aria-label="Sections">'
           + ('<a href="#businesses">Businesses</a>' if biz else '')
           + ('<a href="#commercial-leads">Business leads</a>' if leads else '')
           + ('<a href="#homes">Homes</a>' if homes else '')
           + ('<a href="#other">Annexations &amp; more</a>' if other else '')
           + '<a href="#meetings">Meetings</a><a href="#agendas">Rezonings &amp; agenda items</a></nav>')
    packets_html = ""
    if T["name"] in ("Erwin","Harnett County","Durham") or T.get("agenda_links_only"):
        packets = sorted(state["agendas"].values(),key=lambda a:a["meeting_date"],reverse=True)
        links = "".join(f'<li><a href="{esc(a["url"])}">{esc(a["meeting_date"])} · {esc(a["board"])}</a></li>' for a in packets)
        if links:
            label = "Published agendas" if T.get("agenda_links_only") or T["name"] == "Durham" else "Meeting packets"
            packets_html = f'<details class="how" id="published-agendas"><summary>{label} ({len(packets)})</summary><ul>{links}</ul></details>'
    agenda_intro = ("Follow the published agenda links below for individual cases. Meeting details are indexed separately from case decisions."
                    if T.get("agenda_links_only") else
                    f"Requests heading to the Planning Board and {T['governing']}, one card each. The list on each card shows every meeting where it has appeared, newest first.")
    minutes = state.get("minutes", [])
    minutes_html = ""
    if minutes:
        links = "".join(f'<li><a href="{esc(m["url"])}">{esc(m["date"])} · {esc(m["label"])}</a></li>' for m in minutes[:12])
        minutes_title = "Published meeting documents" if T["name"]=="Stedman" else "Published meeting minutes"
        minutes_html = f'<section><h2>{minutes_title}</h2><p class="sub">Latest indexed PDFs. The archive may have gaps.</p><ul>{links}</ul></section>'
    for gap in state.get("agenda_archive_gaps",[]):
        minutes_html += f'<p class="sub">Original agenda unavailable for {esc(gap["date"])}. <a href="{esc(gap["minutes"])}">Read the meeting minutes</a></p>'
    return f"""<!doctype html>
<html lang="en"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1,viewport-fit=cover">
<title>NextNearby | What's Coming to {T['name']}</title>
<link rel="icon" href="../nextnearby-icon-v2.svg" type="image/svg+xml"><link rel="icon" href="../nextnearby-favicon-v2.png" sizes="32x32" type="image/png"><link rel="apple-touch-icon" sizes="180x180" href="../nextnearby-touch-v2.png">
<meta name="description" content="New businesses, homes, rezonings and developments headed to {T['name']}, and where each one stands in the approval process.">
<link rel="preconnect" href="https://fonts.googleapis.com"><link rel="preconnect" href="https://fonts.gstatic.com" crossorigin>
<link href="https://fonts.googleapis.com/css2?family=Fraunces:opsz,wght@9..144,600;9..144,700&family=Inter:wght@400;600;700&display=swap" rel="stylesheet">
<style>{CSS}</style><link rel="stylesheet" href="../premium-town.css"></head><body class="premium-town"><div class="wrap">
<div class="town-top"><a class="town-brand" aria-label="NextNearby home" href="../">Next<span>Nearby</span>.</a><button id="appearance" type="button" aria-label="Change appearance">System</button></div><header>
<p class="kicker">{esc(T['name'])}, North Carolina &middot; Development records</p>
<h1>What&rsquo;s coming to {T['name']}</h1>
<p class="sub">NextNearby &middot; Discover what&rsquo;s next, nearby.</p>
<p class="lede">Explore local businesses, neighborhoods and development proposals. Follow their progress in public records.</p>
<div class="stats">{stats}</div>
<p class="checked">Last checked {fmt(today)}. Scheduled daily refresh.</p>
{nav}
{recent_changes(dev, today)}
<details class="how"><summary>How does a project get approved?</summary>
<ol><li><b>In review.</b> A property owner or business applies to the town with a site plan, rezoning, or development plan.</li>
<li><b>Approved.</b> Planning staff, the Planning Board, or the {T['governing']} approves it. Larger changes like rezonings get a public hearing.</li>
<li><b>Building.</b> Construction starts after permits are issued.</li>
<li><b>Done.</b> The recorded development stage is complete; a business opening requires separate confirmation.</li></ol>
<p>Meetings are at {T['meeting_place']}. Residents can speak at public hearings.</p></details>
</header>

{'<p><a href="../regions/nc-fayetteville/">Explore Cumberland County and the Sandhills</a></p>' if T.get("cumberland") else ""}
{nearby_links(T["name"])}
{harnett_directory()}
{business_preview(today,T['name'])}
{coverage_html}
{biz_html}
{evidence_html}
{lead_html}
{homes_html}
{other_html}

<section id="meetings"><h2>Upcoming meetings</h2>
<p class="sub">Tap a meeting to open its agenda, or the town calendar entry if the agenda isn&rsquo;t posted yet.</p>
{upcoming_html(state, today)}</section>

<section class="fsec" id="agendas"><h2>Rezonings &amp; agenda items</h2>
<p class="sub">{agenda_intro}</p>
<div class="tools"><div class="filters">{buttons}</div>
<input class="search" type="search" placeholder="Search by street or name" aria-label="Search agenda items"></div>
<h3 class="sub" style="font-weight:700;margin-top:8px">On agendas in the last {RECENT_DAYS} days</h3>
{grid(recent) or '<p class="empty">No matching items indexed in the last 60 days.</p>'}
{('<h3 class="sub" style="font-weight:700;margin-top:32px">Earlier this year</h3>' + grid(earlier)) if earlier else ''}
<p class="none">No projects match. Try a different filter or search.</p></section>

{packets_html}
{minutes_html}
{research_links_html()}
<footer>
<p>Public sources · <a href="{esc(T['map_page'])}">{esc(T['map_label'])}</a> · <a href="{esc(T['agenda_center'])}">{esc(T.get('meeting_label','Meeting information'))}</a>. Records may be incomplete. Confirm details with {esc(T['contact'])}.</p>
</footer>
</div><nav class="town-bottom" aria-label="Main navigation"><a href="../"><span aria-hidden="true">&#8962;</span>Home</a><a href="../map/"><span aria-hidden="true">&#9678;</span>Map</a><a href="../search/"><span aria-hidden="true">&#9906;</span>Search</a><a href="../saved/"><span aria-hidden="true">&#9825;</span>Saved</a><a href="../regions/"><span aria-hidden="true">&#9671;</span>Regions</a></nav><script>{JS}</script><script src="../premium-town.js" defer></script></body></html>"""


def render_index(towns, today):
    """Landing page: distinguish municipal and county-level coverage."""
    def is_county(t):
        return t["name"].strip().casefold().endswith(" county") or t["slug"].endswith("-county")

    def card(t):
        if "directory" in t:
            return (f'<a class="town" data-town="{esc(t["name"])}" data-county="{esc(t["county"])}" '
                    f'href="{esc(t["directory"])}"><p class="sub">Directory only</p><h3>{esc(t["name"])}</h3>'
                    '<span class="go">View municipality &rarr;</span></a>')
        county = is_county(t)
        incomplete = t.get("project_coverage") != "available"
        business = t["business"]
        building = t["building"]
        stats = f'{business} business project{"s" if business != 1 else ""} tracked'
        if not business and t.get("project_total"):
            total = t["project_total"]
            stats = f'{total} development record{"s" if total != 1 else ""} tracked'
        if building:
            stats += f' &middot; {building} recorded under construction'
        elif not incomplete:
            stats += ' &middot; No confirmed construction in tracked records'
        name = t["name"] + (" planning records" if county else "")
        if county and t.get("project_total"):
            stats = str(t["project_total"]) + " county records tracked"
        label = "County-level coverage" if county else "Municipal coverage"
        leads = t.get("commercial_leads", 0)
        return (f'<a class="town" data-town="{esc(t["name"])}" data-county="{esc(t.get("county", "Wake"))}" href="{esc(t["slug"])}/"><p class="sub">{label}</p><h3>{esc(name)}</h3>'
                f'<p>{stats}</p>'
                + (f'<p class="sub">{leads} potential commercial agenda lead{"s" if leads != 1 else ""}</p>' if leads else '')
                + ('<p class="sub">Development coverage incomplete</p>' if incomplete else '')
                + (f'<p class="sub">{t["meetings"]} upcoming meeting{"s" if t["meetings"] != 1 else ""}</p>' if t["meetings"] else '')
                + (f'<p class="sub">{t["agenda_items"]} agenda item{"s" if t["agenda_items"] != 1 else ""} tracked</p>' if t["agenda_items"] else '')
                + f'<span class="go">{"Explore county records" if county else "See what&rsquo;s coming"} &rarr;</span></a>')
    counties = regional_groups(towns)
    active_counties = counties_with_results(towns=towns)
    sections = []
    for c, ts in sorted(counties.items()):
        municipal = [t for t in ts if "directory" in t or not is_county(t)]
        county = [t for t in ts if "directory" not in t and is_county(t)]
        n = len(municipal)
        label = f'{n} {"municipality" if n == 1 else "municipalities"}'
        if county:
            label += ' + county records' if n else ''
            if not n:
                label = 'County records'
        sections.append(f'<section class="region-county" data-has-results="{int(c in active_counties)}"><h2 class="county">{esc(c)} County <span>{label}</span></h2>'
                        f'<div class="towns">{"".join(card(t) for t in (county + municipal if c=="Harnett" else municipal + county))}</div></section>')
    cards = "".join(sections)
    from business_categories import CATEGORIES
    categories = "".join(f'<a href="search/?type={key}">{esc(label)} <span aria-hidden="true">›</span></a>' for key, label in CATEGORIES.items())
    from community_home import upgrade_home
    markup = f"""<!doctype html>
<html lang="en"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1,viewport-fit=cover">
<meta name="theme-color" content="#0c192b"><title>NextNearby | Discover what's next</title>
<link rel="icon" href="nextnearby-icon-v2.svg"><link rel="apple-touch-icon" href="nextnearby-touch-v2.png">
<meta name="description" content="Discover incoming businesses, neighborhoods and local development records across North Carolina.">
<link rel="canonical" href="https://nextnearby.onrender.com/">
<link rel="sitemap" type="application/xml" href="sitemap.xml">
<meta property="og:type" content="website">
<meta property="og:title" content="NextNearby | Discover what's next">
<meta property="og:url" content="https://nextnearby.onrender.com/">
<meta property="og:description" content="Follow proposed businesses, housing and municipal development projects in North Carolina.">
<script type="application/ld+json">{{"@context":"https://schema.org","@type":"WebSite","name":"NextNearby","url":"https://nextnearby.onrender.com/","inLanguage":"en-US"}}</script>
<link rel="stylesheet" href="premium.css"></head><body>
<div class="premium-shell">
<header class="premium-header"><a class="wordmark" aria-label="NextNearby home" href="./">Next<span>Nearby</span>.</a><a class="nn-header-advertise" href="advertise/">Advertise</a><button id="appearance" type="button" aria-label="Change appearance">System</button></header>
<main>
<div class="location-line">North Carolina <a href="regions/">Change region &rsaquo;</a></div>
<section class="hero"><p class="eyebrow">WHAT’S NEW NEAR YOU</p><h1>Discover what&rsquo;s next,<br> nearby.</h1><p>Find new businesses and developments in your community.</p>
<form action="search/" method="get" class="global-search"><label class="sr" for="global-query">Search developments</label><input id="global-query" name="q" type="search" placeholder="Search businesses or projects"><button type="submit">Search</button></form></section>
<a id="home-updates" href="saved/#update-inbox" hidden><strong id="home-update-count"></strong><span>Review updates &rsaquo;</span></a>
<nav class="quick-grid" aria-label="Explore developments"><a href="business-verification/"><svg aria-hidden="true" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.7" stroke-linecap="round" stroke-linejoin="round"><path d="M3 9l2-5h14l2 5v3a3 3 0 0 1-5 2 3 3 0 0 1-4 0 3 3 0 0 1-4 0 3 3 0 0 1-5-2zM5 15v6h14v-6M10 21v-5h4v5M3 9h18"/></svg><span>Businesses</span></a><a href="search/?category=homes"><svg aria-hidden="true" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.7" stroke-linecap="round" stroke-linejoin="round"><path d="M3 11l9-8 9 8v10H3zM9 21v-7h6v7"/></svg><span>Housing</span></a><a href="map/"><svg aria-hidden="true" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.7" stroke-linecap="round" stroke-linejoin="round"><path d="M3 5l6-2 6 2 6-2v16l-6 2-6-2-6 2zM9 3v16M15 5v16"/></svg><span>Map</span></a><a href="regions/"><svg aria-hidden="true" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.7" stroke-linecap="round" stroke-linejoin="round"><path d="M12 2l10 5-10 5L2 7zM2 12l10 5 10-5M2 17l10 5 10-5"/></svg><span>Regions</span></a></nav>
{business_preview(today)}
<aside class="nn-partner-invitation" aria-labelledby="nn-partner-title"><div><p class="nn-partner-kicker">NEXTNEARBY LOCAL PARTNERS</p><h2 id="nn-partner-title">Local growth. Local visibility.</h2><p>Introduce your business to people exploring what&rsquo;s new in their communities.</p></div><a class="nn-partner-cta" href="advertise/">Advertise with us <span aria-hidden="true">&rsaquo;</span></a></aside>
<nav class="mobile-home-shortcuts" aria-label="More discovery tools"><a href="#areas">Find my town</a><a href="saved/#followed-towns">My Towns</a><a href="updates/">Latest updates</a><a href="search/#intel">Intelligence</a><a href="#areas">All tools</a></nav><section class="business-discovery"><div class="section-head"><h2>Browse businesses</h2><a href="search/?category=business">View all &rsaquo;</a></div><div class="business-tiles">{categories}</div></section><section class="discovery"><div class="section-head"><h2>Explore what's next</h2><a href="search/">All projects &rsaquo;</a></div><div class="feature-grid"><a class="feature feature-primary" href="announcement-leads/"><p class="eyebrow">DISCOVERY</p><h3>Recent announcements</h3><p>Explore newly reported development leads.</p><span>Explore &rarr;</span></a><a class="feature" href="map/"><p class="eyebrow">MAP EXPLORER</p><h3>See developments on the map</h3><p>Explore locations with reported coordinates.</p><span>Open map &rarr;</span></a></div></section>
<section class="discovery"><div class="section-head"><h2>Recent development updates</h2><a href="updates/">View updates &rsaquo;</a></div><div class="feature-grid"><a class="feature" href="updates/"><h3>Latest local updates</h3><p>New projects and changes found in public records.</p></a><a class="feature" href="updates/?following=1"><h3>Updates from My Towns</h3><p>Follow developments in communities you choose.</p></a></div></section><section id="my-towns" hidden><div class="section-head"><h2>My Towns</h2><a href="saved/#followed-towns">Manage &rsaquo;</a></div><p class="muted">Follow communities for quick access to local development records.</p><div id="followed-home" class="business-tiles"></div></section><section id="areas"><p id="follow-feedback" role="status"></p><div class="section-head"><h2>Explore your area</h2><a href="regions/">All regions &rsaquo;</a></div><p class="muted"><a href="counties/">Browse all 100 North Carolina counties &rsaquo;</a> &middot; Directory-only towns have no dedicated project page yet.</p><label class="sr" for="town-search">Find a town or county</label><input id="town-search" type="search" placeholder="Find a town or county" autocomplete="off"><p id="town-results" role="status" aria-live="polite" class="muted"></p>{cards}</section>
<section class="more-sources"><h2>More projects to explore</h2><p class="muted">Possible projects by county. Not yet confirmed.</p><a href="county-leads/harnett/">Harnett commercial permits</a><a href="county-leads/harnett-projects/">Harnett planning projects</a><a href="county-leads/orange/">Orange County development leads</a><a href="county-leads/durham-region/">Durham City &amp; County planning leads</a><a href="county-leads/johnston/">Johnston commercial permits</a><a href="/county-leads/wilson/">Wilson County research leads</a></section>
</main><footer><a href="research-leads/">Research snapshots</a> &middot; <a href="source-health/">Source coverage</a><p>Last checked {fmt(today)}. Public records may be incomplete; verify with the relevant authority.</p></footer></div>
<nav class="bottom-nav" aria-label="Main navigation"><a href="./" aria-current="page"><span aria-hidden="true">&#8962;</span>Home</a><a href="map/"><span aria-hidden="true">&#9678;</span>Map</a><a href="search/"><span aria-hidden="true">&#9906;</span>Search</a><a href="saved/"><span aria-hidden="true">&#9825;</span>Saved</a><a href="regions/"><span aria-hidden="true">&#9671;</span>Regions</a></nav>
<script src="my-towns.js" defer></script><script src="premium.js" defer></script><script src="favorites.js" defer></script><script src="update-summary.js" defer></script><script src="home-updates.js" defer></script></body></html>"""
    return upgrade_home(markup, fmt(today))

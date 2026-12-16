"""Read-only self-service views for synthetic members."""
from contextlib import closing
from datetime import date, timedelta
from html import escape
import json
import re

from accounts import member, resolve
from monetization import preview
from promotions import quote


def money(cents):
    return f"${cents // 100}.{cents % 100:02d}"


def timeline(data, config, today):
    if not data["offer"]:
        return "Standard test pricing."
    if not data["until"]:
        return "Locked monthly rate. No scheduled end date."
    end = date.fromisoformat(data["until"])
    days = (end - today).days
    remaining = "Ends today" if days == 0 else f"{days} day{'s' if days != 1 else ''} until the last day"
    next_plan = preview(config, "explorer" if data["temporary"] else data["plan"])
    after = (end + timedelta(days=1)).isoformat()
    return (f"{remaining}. Benefit through {end.isoformat()}. From {after}, "
            f"{next_plan['name']} at {money(next_plan['monthly_cents'])} per month "
            "using today’s test prices.")


def check_offer(store, config, current, code, today):
    unavailable = "This code is unavailable for your account."
    code = code.strip().upper()
    if not re.fullmatch("[A-Z0-9_-]{3,40}",code) or not current["active"]:
        return unavailable
    if current["offer"] == code:
        return "Already active. Checking this code does not restart or extend the benefit."
    with closing(store.connect()) as db:
        row = db.execute("SELECT payload FROM records WHERE kind='offer' AND id=?", (code,)).fetchone()
    if not row:
        return unavailable
    raw = json.loads(row[0])
    raw.pop("duration_days",None)
    result = quote(raw,config,today,current["plan"]!="explorer")
    if not result["eligible_preview"]:
        return unavailable
    temporary = bool(result["benefit_end_inclusive"])
    end = result["benefit_end_inclusive"] or ("" if raw["kind"]=="grandfathered" else result["offer_end"])
    proposal = dict(offer=code,plan=result["plan"],temporary=temporary,until=end)
    price = result["preview_monthly_cents"]
    standard = result["standard_monthly_cents"]
    label = preview(config,result["plan"])["name"]
    warning = " This replaces the current benefit if assigned. Offers do not stack." if current["offer"] else ""
    return (f"Eligible preview · {label} at {money(price)} per month. "
            f"Standard price {money(standard)}. Offer available through {result['offer_end']}. "
            f"If assigned today: {timeline(proposal,config,today)}{warning}")


def panel(store, name, token, today, code=None):
    config = store.pricing()[1]
    stored = member(store,name)
    _, current, features = resolve(stored,config,today)
    raw = stored[1]
    label = preview(config,current["plan"])["name"]
    lines = [f'<article><h2>{escape(label)}</h2>',
             f'<p>Monthly preview {money(current["cents"])} · Billing disabled</p>']
    if current["offer"]:
        lines.append(f'<p>Active code · {escape(current["offer"])}</p>')
    elif raw["offer"]:
        lines.append(f'<p>{escape(raw["offer"])} ended on {escape(raw["until"])}.</p>')
    lines.append(f'<p>{escape(timeline(current,config,today))}</p>')
    lines.append('<details><summary>Included features</summary><ul>')
    lines.extend(f'<li>{escape(f.replace("_"," ").capitalize())}</li>' for f in features)
    lines.append('</ul></details></article>')
    lines.append(f"""<article><h2>Check a test offer</h2>
        <p>Only the owner can apply an offer. No account changes, charges or automatic renewal.</p>
        <form method="post" action="/#offer-result">
        <input type="hidden" name="token" value="{escape(token)}">
        <label>Offer code<input name="code" maxlength="40" required autocomplete="off"></label>
        <button name="action" value="preview_offer">Check eligibility</button></form>""")
    if code is not None:
        message = check_offer(store,config,current,code,today)
        lines.append(f'<p id="offer-result" tabindex="-1">{escape(message)}</p>')
    lines.append('</article><details><summary>Compare membership plans</summary>')
    for plan in config["plans"]:
        plan_data = preview(config,plan["id"])
        features = ", ".join(f.replace("_"," ") for f in plan_data["features"])
        lines.append(f'<h3>{escape(plan["name"])} · {money(plan["monthly_cents"])}/month</h3><p>{escape(features)}</p>')
    lines.append('</details>')
    return "".join(lines)

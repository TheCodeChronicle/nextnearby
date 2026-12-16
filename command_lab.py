"""Generate a standalone offline commercial planning dashboard. No live actions."""
import argparse
import html
import json
from pathlib import Path
from monetization import load,preview
ROOT=Path(__file__).resolve().parent

def render(config):
    esc=lambda v:html.escape(str(v),quote=True)
    plans=[preview(config,p["id"]) for p in config["plans"]]
    options="".join(f'<option value="{esc(p["id"])}">{esc(p["name"])}</option>' for p in plans)
    inputs="".join(f'<label>{esc(p["name"])} members (USD {p["monthly_cents"]/100:.2f}/mo)<input type="number" min="0" max="1000000" step="1" value="0" data-rate="{p["monthly_cents"]}"></label>' for p in plans)
    sponsors="".join(f'<label>{esc(p["id"].replace("_"," ").title())} sponsors (USD {p["monthly_cents"]/100:.2f}/mo)<input type="number" min="0" max="1000000" step="1" value="0" data-rate="{p["monthly_cents"]}"></label>' for p in config["sponsorships"])
    data=esc(json.dumps(plans,ensure_ascii=False))
    return f"""<!doctype html><html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><meta http-equiv="Content-Security-Policy" content="default-src 'none'; style-src 'unsafe-inline'; script-src 'unsafe-inline'; base-uri 'none'; form-action 'none'"><title>NextNearby Command Lab</title><style>
*{{box-sizing:border-box}}body{{margin:0;background:#0b1524;color:#f2f7fc;font:16px/1.5 system-ui,sans-serif}}main{{max-width:1080px;margin:auto;padding:24px 16px}}h1{{color:#40d9b0;letter-spacing:-1px}}h2{{font-size:20px}}section{{background:#17273a;border:1px solid #304256;border-radius:18px;padding:20px;margin:16px 0}}.grid{{display:grid;grid-template-columns:repeat(auto-fit,minmax(min(100%,230px),1fr));gap:14px}}label{{display:grid;gap:6px;font-size:14px;color:#d3e3ee}}input,select,button{{min-height:44px;font:inherit;color:#f2f7fc;background:#0b1524;border:1px solid #587087;border-radius:10px;padding:9px;width:100%}}button{{cursor:pointer}}output{{font-size:30px;font-weight:700;color:#40d9b0}}p,small{{color:#b2c1d2}}a:focus-visible,button:focus-visible,input:focus-visible,select:focus-visible{{outline:3px solid #40d9b0}}.notice{{border-left:4px solid #40d9b0;padding-left:12px}}
</style></head><body><main><h1>NextNearby. Command Lab</h1><p class="notice">Offline test mode. No real accounts, payments, campaign publication or access changes. All revenue figures are hypothetical gross amounts.</p>
<section><h2>Membership preview</h2><label>Membership tier<select id="plan">{options}</select></label><div id="plan-result" data-plans="{data}" aria-live="polite"></div></section>
<section><h2>Revenue scenario</h2><div class="grid">{inputs}{sponsors}</div><p>Monthly gross revenue</p><output id="monthly">$0.00</output><p>Annualized gross revenue</p><output id="annual">$0.00</output><p>Excludes costs, taxes, discounts and payment fees.</p><button id="reset" type="button">Reset scenario</button></section>
<section><h2>Promotional price preview</h2><div class="grid"><label>Discount percentage<input id="discount" type="number" min="0" max="100" step="1" value="0"></label><label>Fixed discount in dollars<input id="fixed" type="number" min="0" max="100000" step="0.01" value="0"></label><label>Discount type<select id="discount-kind"><option value="percent">Percentage</option><option value="fixed">Fixed dollars</option></select></label></div><p>Simulated monthly price for selected membership</p><output id="promo">$0.00</output><p>Single offer only. No coupon redemption, renewal or entitlement changes.</p></section>
</main><script>
"use strict";
const el=id=>document.getElementById(id),plans=JSON.parse(el("plan-result").dataset.plans),counts=[...document.querySelectorAll("[data-rate]")],money=c=>new Intl.NumberFormat("en-US",{{style:"currency",currency:"USD"}}).format(c/100);
function number(e,max){{const v=e.valueAsNumber;return Number.isFinite(v)?Math.max(0,Math.min(max,v)):0}}
function show(){{const p=plans.find(p=>p.id===el("plan").value)||plans[0],r=el("plan-result");r.replaceChildren();const title=document.createElement("h3");title.textContent=p.name+" · "+money(p.monthly_cents)+"/mo";r.append(title);const benefits=document.createElement("ul");for(const f of p.features){{const li=document.createElement("li");li.textContent=f.replaceAll("_"," ");benefits.append(li)}}r.append(benefits);const limits=document.createElement("p");limits.textContent="Proposed saved project limit: "+(p.saved_limit??"Unlimited")+" · Proposed town limit: "+(p.town_limit??"Unlimited");r.append(limits);const total=counts.reduce((sum,e)=>sum+Math.floor(number(e,1000000))*Number(e.dataset.rate),0);el("monthly").textContent=money(total);el("annual").textContent=money(total*12);const price=el("discount-kind").value==="percent"?Math.round(p.monthly_cents*(100-Math.floor(number(el("discount"),100)))/100):Math.max(0,p.monthly_cents-Math.round(number(el("fixed"),100000)*100));el("promo").textContent=money(price)}}
for(const e of document.querySelectorAll("input,select"))e.addEventListener("input",show);el("reset").addEventListener("click",()=>{{counts.forEach(e=>e.value=0);show()}});show();
</script></body></html>"""

def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--output",type=Path,required=True)
    out=p.parse_args().output.resolve()
    if out==ROOT or ROOT in out.parents:
        raise SystemExit("Output must be outside repository")
    out.write_text(render(load()),encoding="utf-8")
if __name__=="__main__":main()

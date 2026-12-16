"""Pure test-mode promotion and membership price previews.
No customer records, payments, redemptions or entitlement enforcement.
"""
from datetime import date,timedelta
import re
from monetization import validate,preview

KINDS={"percent","fixed","trial","complimentary","grandfathered"}

def normalize_offer(raw,config):
    validate(config)
    if raw.get("mode")!="test" or raw.get("enabled_live") is not False:
        raise ValueError("Only test-mode offers supported")
    if not isinstance(raw.get("code"),str) or not re.fullmatch(r"[A-Z0-9_-]{3,40}",raw["code"]):
        raise ValueError("Invalid offer code")
    kind=raw.get("kind")
    if kind not in KINDS:
        raise ValueError("Unknown offer kind")
    plan=preview(config,raw.get("plan"))
    if plan["monthly_cents"]==0:
        raise ValueError("Offer must target a paid tier")
    start=date.fromisoformat(raw["start"])
    end=raw.get("end")
    duration=raw.get("duration_days")
    if (end is None)==(duration is None):
        raise ValueError("Choose exactly one of end date or duration")
    if duration is not None:
        if type(duration) is not int or not 1<=duration<=3660:
            raise ValueError("Invalid offer duration")
        end=start+timedelta(days=duration-1)
    else:
        end=date.fromisoformat(end)
    if not 0<=(end-start).days<3660:
        raise ValueError("Invalid offer window")
    value=raw.get("value")
    if kind=="percent" and (type(value) is not int or not 1<=value<=100):
        raise ValueError("Percentage must be 1 to 100")
    if kind in {"fixed","grandfathered"} and (type(value) is not int or not 0<=value<=plan["monthly_cents"]):
        raise ValueError("Invalid promotional price or discount")
    if kind in {"trial","complimentary"} and value is not None:
        raise ValueError("Free offers do not need a monetary value")
    benefit_days=raw.get("benefit_days")
    if kind in {"trial","complimentary"}:
        if type(benefit_days) is not int or not 1<=benefit_days<=366:
            raise ValueError("Free benefit duration required")
    elif benefit_days is not None:
        raise ValueError("Benefit days only for trial or complimentary")
    if kind=="grandfathered" and raw.get("existing_member_only") is not True:
        raise ValueError("Grandfathered rate requires existing member eligibility")
    if raw.get("state") not in {"draft","scheduled","paused","cancelled"}:
        raise ValueError("Invalid state")
    return {**raw,"start":start.isoformat(),"end":end.isoformat(),
            "duration_days":(end-start).days+1,"preview_only":True}

def quote(raw,config,on,existing_member=False):
    offer=normalize_offer(raw,config)
    plan=preview(config,offer["plan"])
    base=plan["monthly_cents"]
    eligible=(offer["state"]=="scheduled" and offer["start"]<=on.isoformat()<=offer["end"]
              and (not offer.get("existing_member_only") or existing_member is True))
    price=base
    benefit_end=None
    if eligible:
        kind=offer["kind"]
        value=offer.get("value")
        if kind=="percent":
            price=(base*(100-value)+50)//100
        elif kind=="fixed":
            price=max(0,base-value)
        elif kind=="grandfathered":
            price=value
        elif kind in {"trial","complimentary"}:
            price=0
            benefit_end=(on+timedelta(days=offer["benefit_days"]-1)).isoformat()
    return {"plan":plan["id"],"standard_monthly_cents":base,
            "preview_monthly_cents":price,"eligible_preview":eligible,
            "benefit_end_inclusive":benefit_end,"offer_end":offer["end"],
            "billing_enabled":False,"preview_only":True,
            "terms":"Single offer preview; no automatic renewal or redemption."}
